#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/../allforcare_ra10_system" && pwd)"
ENV_FILE="${1:-$SCRIPT_DIR/azure.env}"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "Missing $ENV_FILE. Copy azure.env.example to azure.env and fill in all values."
  exit 1
fi
# shellcheck disable=SC1090
source "$ENV_FILE"

required=(SUBSCRIPTION_ID LOCATION RESOURCE_GROUP ACR_NAME CONTAINERAPPS_ENV LOG_ANALYTICS_WORKSPACE POSTGRES_SERVER POSTGRES_DATABASE POSTGRES_ADMIN POSTGRES_PASSWORD BACKEND_APP FRONTEND_APP SECRET_KEY ADMIN_EMAIL ADMIN_PASSWORD)
for var in "${required[@]}"; do
  if [[ -z "${!var:-}" || "${!var}" == *CHANGE_ME* ]]; then
    echo "Set $var in $ENV_FILE"
    exit 1
  fi
done

command -v az >/dev/null || { echo "Azure CLI is required."; exit 1; }
command -v docker >/dev/null || { echo "Docker is required."; exit 1; }

az account set --subscription "$SUBSCRIPTION_ID"
az provider register --namespace Microsoft.App --wait
az provider register --namespace Microsoft.OperationalInsights --wait
az provider register --namespace Microsoft.ContainerRegistry --wait
az provider register --namespace Microsoft.DBforPostgreSQL --wait
az extension add --name containerapp --upgrade --yes

az group create --name "$RESOURCE_GROUP" --location "$LOCATION" --output none
az monitor log-analytics workspace create --resource-group "$RESOURCE_GROUP" --workspace-name "$LOG_ANALYTICS_WORKSPACE" --location "$LOCATION" --output none
WORKSPACE_ID=$(az monitor log-analytics workspace show --resource-group "$RESOURCE_GROUP" --workspace-name "$LOG_ANALYTICS_WORKSPACE" --query customerId -o tsv)
WORKSPACE_KEY=$(az monitor log-analytics workspace get-shared-keys --resource-group "$RESOURCE_GROUP" --workspace-name "$LOG_ANALYTICS_WORKSPACE" --query primarySharedKey -o tsv)

az acr create --resource-group "$RESOURCE_GROUP" --name "$ACR_NAME" --sku Standard --admin-enabled true --output none
ACR_SERVER=$(az acr show --name "$ACR_NAME" --query loginServer -o tsv)
ACR_USER=$(az acr credential show --name "$ACR_NAME" --query username -o tsv)
ACR_PASS=$(az acr credential show --name "$ACR_NAME" --query passwords[0].value -o tsv)

az postgres flexible-server create \
  --resource-group "$RESOURCE_GROUP" \
  --name "$POSTGRES_SERVER" \
  --location "$LOCATION" \
  --admin-user "$POSTGRES_ADMIN" \
  --admin-password "$POSTGRES_PASSWORD" \
  --sku-name Standard_D2s_v3 \
  --tier GeneralPurpose \
  --storage-size 128 \
  --version 16 \
  --public-access 0.0.0.0 \
  --yes --output none
az postgres flexible-server db create --resource-group "$RESOURCE_GROUP" --server-name "$POSTGRES_SERVER" --database-name "$POSTGRES_DATABASE" --output none

az containerapp env create \
  --name "$CONTAINERAPPS_ENV" \
  --resource-group "$RESOURCE_GROUP" \
  --location "$LOCATION" \
  --logs-workspace-id "$WORKSPACE_ID" \
  --logs-workspace-key "$WORKSPACE_KEY" \
  --output none

az acr login --name "$ACR_NAME"
docker build -t "$ACR_SERVER/allforcare-ra10-backend:1.0" "$PROJECT_DIR/backend"
docker push "$ACR_SERVER/allforcare-ra10-backend:1.0"

# Create backend first to obtain its URL.
DB_URL="postgresql+psycopg://${POSTGRES_ADMIN}:${POSTGRES_PASSWORD}@${POSTGRES_SERVER}.postgres.database.azure.com:5432/${POSTGRES_DATABASE}?sslmode=require"
az containerapp create \
  --name "$BACKEND_APP" \
  --resource-group "$RESOURCE_GROUP" \
  --environment "$CONTAINERAPPS_ENV" \
  --image "$ACR_SERVER/allforcare-ra10-backend:1.0" \
  --registry-server "$ACR_SERVER" \
  --registry-username "$ACR_USER" \
  --registry-password "$ACR_PASS" \
  --target-port 8000 \
  --ingress external \
  --min-replicas 1 \
  --max-replicas 3 \
  --cpu 1.0 --memory 2Gi \
  --secrets db-url="$DB_URL" jwt-secret="$SECRET_KEY" admin-password="$ADMIN_PASSWORD" \
  --env-vars DATABASE_URL=secretref:db-url SECRET_KEY=secretref:jwt-secret ADMIN_EMAIL="$ADMIN_EMAIL" ADMIN_PASSWORD=secretref:admin-password FRONTEND_ORIGIN="https://placeholder.invalid" \
  --output none
BACKEND_FQDN=$(az containerapp show --name "$BACKEND_APP" --resource-group "$RESOURCE_GROUP" --query properties.configuration.ingress.fqdn -o tsv)
BACKEND_URL="https://${BACKEND_FQDN}"

docker build --build-arg VITE_API_URL="$BACKEND_URL" -t "$ACR_SERVER/allforcare-ra10-frontend:1.0" "$PROJECT_DIR/frontend"
docker push "$ACR_SERVER/allforcare-ra10-frontend:1.0"
az containerapp create \
  --name "$FRONTEND_APP" \
  --resource-group "$RESOURCE_GROUP" \
  --environment "$CONTAINERAPPS_ENV" \
  --image "$ACR_SERVER/allforcare-ra10-frontend:1.0" \
  --registry-server "$ACR_SERVER" \
  --registry-username "$ACR_USER" \
  --registry-password "$ACR_PASS" \
  --target-port 80 \
  --ingress external \
  --min-replicas 1 \
  --max-replicas 3 \
  --cpu 0.5 --memory 1Gi \
  --output none
FRONTEND_FQDN=$(az containerapp show --name "$FRONTEND_APP" --resource-group "$RESOURCE_GROUP" --query properties.configuration.ingress.fqdn -o tsv)
FRONTEND_URL="https://${FRONTEND_FQDN}"

az containerapp update --name "$BACKEND_APP" --resource-group "$RESOURCE_GROUP" --set-env-vars FRONTEND_ORIGIN="$FRONTEND_URL" --output none

# Restrict PostgreSQL firewall to Azure services as a starter configuration.
# For production, replace this with private networking and remove public access.
az postgres flexible-server firewall-rule create \
  --resource-group "$RESOURCE_GROUP" \
  --name "$POSTGRES_SERVER" \
  --rule-name AllowAzureServices \
  --start-ip-address 0.0.0.0 \
  --end-ip-address 0.0.0.0 \
  --output none

cat <<SUMMARY
Deployment complete.
Portal: $FRONTEND_URL
API:    $BACKEND_URL
Docs:   $BACKEND_URL/docs

Next required steps:
1. Sign in and change the temporary administrator password.
2. Configure Microsoft Entra ID/MFA.
3. Configure private PostgreSQL networking.
4. Add custom domains and managed certificates.
5. Complete DPIA, penetration testing, backups and restoration testing before live patient data.
SUMMARY
