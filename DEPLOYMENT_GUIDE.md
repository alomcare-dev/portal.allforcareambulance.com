# Allfor Care RA10 Azure Deployment Guide

## What this pack deploys

- React frontend in Azure Container Apps
- FastAPI backend in Azure Container Apps
- Azure Container Registry
- Azure Database for PostgreSQL Flexible Server
- Log Analytics workspace
- HTTPS on the default Azure domains

## Prerequisites

Install:

1. Docker Desktop
2. Azure CLI
3. An active Azure subscription

Log in:

```bash
az login
az account list --output table
```

## Prepare settings

From the `deployment` folder:

```bash
cp azure.env.example azure.env
```

Edit `azure.env` and replace every `CHANGE_ME` value. Azure Container Registry and PostgreSQL server names must be globally unique and lowercase.

Generate a secret:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

## Deploy

From the package root:

```bash
./deployment/deploy-azure.sh
```

On Windows, run this from WSL or Git Bash. Alternatively, use Azure Cloud Shell and upload the package.

## Important networking note

The automated script uses a temporary public PostgreSQL configuration so the first deployment is straightforward. Before live patient data, migrate PostgreSQL to private networking/private endpoint and disable public access.

## Custom domains

Create CNAME records with your DNS provider after deployment:

- `portal.allforcareambulance.com` -> frontend Container App FQDN
- `api.allforcareambulance.com` -> backend Container App FQDN

Then run the commands in `deployment/custom-domain-commands.txt`.

## Authentication

The starter application has local JWT login. Before live use, configure Microsoft Entra ID and MFA through Azure Container Apps authentication or modify the application for direct Entra integration.

## Minimum live-use checklist

- Change the initial administrator password
- Require MFA
- Set least-privilege roles
- Private database networking
- Encrypted backups and tested restoration
- DPIA and privacy notice
- Clinical safety assessment
- Penetration testing
- Automatic inactivity logout
- Malware scanning for uploads
- Incident response and disaster recovery procedures
- Audit-log review process

## Update deployment

After code changes:

```bash
source deployment/azure.env
az acr login --name "$ACR_NAME"
docker build -t "$ACR_NAME.azurecr.io/allforcare-ra10-backend:1.1" allforcare_ra10_system/backend
docker push "$ACR_NAME.azurecr.io/allforcare-ra10-backend:1.1"
az containerapp update --name "$BACKEND_APP" --resource-group "$RESOURCE_GROUP" --image "$ACR_NAME.azurecr.io/allforcare-ra10-backend:1.1"
```

Build the frontend with the active API URL using `--build-arg VITE_API_URL=https://...` and update it in the same way.
