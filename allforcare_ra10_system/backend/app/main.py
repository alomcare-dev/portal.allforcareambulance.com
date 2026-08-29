from datetime import datetime, timedelta, timezone
from enum import Enum
import os
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, ConfigDict
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./allforcare.db")
SECRET_KEY = os.getenv("SECRET_KEY", "change-this-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 60

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

class Role(str, Enum):
    admin = "admin"
    operations = "operations"
    clinician = "clinician"
    dispatcher = "dispatcher"
    quality = "quality"
    readonly = "readonly"

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(255))
    hashed_password: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(50), default=Role.readonly.value)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

class Patient(Base):
    __tablename__ = "patients"
    id: Mapped[int] = mapped_column(primary_key=True)
    patient_number: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    first_name: Mapped[str] = mapped_column(String(100))
    last_name: Mapped[str] = mapped_column(String(100))
    date_of_birth: Mapped[Optional[datetime]] = mapped_column(Date, nullable=True)
    nhs_number: Mapped[Optional[str]] = mapped_column(String(30), nullable=True, index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    emergency_contact: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    medical_conditions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    allergies: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    medications: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mobility_needs: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    communication_needs: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    safeguarding_alert: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_obtained: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class Booking(Base):
    __tablename__ = "bookings"
    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    pickup: Mapped[str] = mapped_column(Text)
    destination: Mapped[str] = mapped_column(Text)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    priority: Mapped[str] = mapped_column(String(30), default="routine")
    status: Mapped[str] = mapped_column(String(30), default="booked")
    vehicle: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    crew: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

class Triage(Base):
    __tablename__ = "triage_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    presenting_problem: Mapped[str] = mapped_column(Text)
    assessment: Mapped[str] = mapped_column(Text)
    advice: Mapped[str] = mapped_column(Text)
    outcome: Mapped[str] = mapped_column(String(100))
    escalated_to_999: Mapped[bool] = mapped_column(Boolean, default=False)
    clinician: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_email: Mapped[str] = mapped_column(String(255), index=True)
    action: Mapped[str] = mapped_column(String(100))
    entity: Mapped[str] = mapped_column(String(100))
    entity_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

Base.metadata.create_all(bind=engine)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class PatientCreate(BaseModel):
    patient_number: str
    first_name: str
    last_name: str
    date_of_birth: Optional[str] = None
    nhs_number: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    emergency_contact: Optional[str] = None
    medical_conditions: Optional[str] = None
    allergies: Optional[str] = None
    medications: Optional[str] = None
    mobility_needs: Optional[str] = None
    communication_needs: Optional[str] = None
    safeguarding_alert: bool = False
    consent_obtained: bool = False

class PatientOut(PatientCreate):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class BookingCreate(BaseModel):
    patient_id: int
    pickup: str
    destination: str
    scheduled_at: datetime
    priority: str = "routine"
    status: str = "booked"
    vehicle: Optional[str] = None
    crew: Optional[str] = None
    notes: Optional[str] = None

class BookingOut(BookingCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)

class TriageCreate(BaseModel):
    patient_id: int
    presenting_problem: str
    assessment: str
    advice: str
    outcome: str
    escalated_to_999: bool = False
    clinician: str

class TriageOut(TriageCreate):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_token(subject: str):
    expiry = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_MINUTES)
    return jwt.encode({"sub": subject, "exp": expiry}, SECRET_KEY, algorithm=ALGORITHM)

def current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    exc = HTTPException(status_code=401, detail="Invalid authentication credentials")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        if not email:
            raise exc
    except JWTError:
        raise exc
    user = db.scalar(select(User).where(User.email == email))
    if not user or not user.is_active:
        raise exc
    return user

def require_write(user: User = Depends(current_user)):
    if user.role == Role.readonly.value:
        raise HTTPException(status_code=403, detail="Read-only account")
    return user

def audit(db: Session, user: User, action: str, entity: str, entity_id: Optional[int] = None):
    db.add(AuditLog(user_email=user.email, action=action, entity=entity, entity_id=entity_id))
    db.commit()

app = FastAPI(title="Allfor Care RA10 Ambulance Management API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=[os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def seed_admin():
    db = SessionLocal()
    try:
        email = os.getenv("ADMIN_EMAIL", "admin@allforcare.local")
        if not db.scalar(select(User).where(User.email == email)):
            db.add(User(email=email, full_name="System Administrator", hashed_password=pwd_context.hash(os.getenv("ADMIN_PASSWORD", "ChangeMe123!")), role=Role.admin.value))
            db.commit()
    finally:
        db.close()

@app.get("/health")
def health():
    return {"status": "ok", "service": "Allfor Care RA10"}

@app.post("/auth/token", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == form.username))
    if not user or not pwd_context.verify(form.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")
    return Token(access_token=create_token(user.email))

@app.get("/me")
def me(user: User = Depends(current_user)):
    return {"email": user.email, "full_name": user.full_name, "role": user.role}

@app.get("/dashboard")
def dashboard(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return {
        "patients": len(db.scalars(select(Patient)).all()),
        "bookings": len(db.scalars(select(Booking)).all()),
        "triage_records": len(db.scalars(select(Triage)).all()),
        "999_escalations": len(db.scalars(select(Triage).where(Triage.escalated_to_999 == True)).all()),
    }

@app.get("/patients", response_model=list[PatientOut])
def list_patients(q: Optional[str] = None, db: Session = Depends(get_db), user: User = Depends(current_user)):
    stmt = select(Patient).order_by(Patient.last_name, Patient.first_name)
    if q:
        term = f"%{q}%"
        stmt = stmt.where((Patient.first_name.ilike(term)) | (Patient.last_name.ilike(term)) | (Patient.patient_number.ilike(term)) | (Patient.nhs_number.ilike(term)))
    return list(db.scalars(stmt).all())

@app.post("/patients", response_model=PatientOut)
def create_patient(data: PatientCreate, db: Session = Depends(get_db), user: User = Depends(require_write)):
    payload = data.model_dump()
    if payload["date_of_birth"]:
        payload["date_of_birth"] = datetime.strptime(payload["date_of_birth"], "%Y-%m-%d").date()
    patient = Patient(**payload)
    db.add(patient)
    db.commit(); db.refresh(patient)
    audit(db, user, "create", "patient", patient.id)
    return patient

@app.get("/patients/{patient_id}", response_model=PatientOut)
def get_patient(patient_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    patient = db.get(Patient, patient_id)
    if not patient:
        raise HTTPException(404, "Patient not found")
    return patient

@app.post("/bookings", response_model=BookingOut)
def create_booking(data: BookingCreate, db: Session = Depends(get_db), user: User = Depends(require_write)):
    if not db.get(Patient, data.patient_id):
        raise HTTPException(404, "Patient not found")
    booking = Booking(**data.model_dump())
    db.add(booking); db.commit(); db.refresh(booking)
    audit(db, user, "create", "booking", booking.id)
    return booking

@app.get("/bookings", response_model=list[BookingOut])
def list_bookings(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return list(db.scalars(select(Booking).order_by(Booking.scheduled_at.desc())).all())

@app.post("/triage", response_model=TriageOut)
def create_triage(data: TriageCreate, db: Session = Depends(get_db), user: User = Depends(require_write)):
    if not db.get(Patient, data.patient_id):
        raise HTTPException(404, "Patient not found")
    triage = Triage(**data.model_dump())
    db.add(triage); db.commit(); db.refresh(triage)
    audit(db, user, "create", "triage", triage.id)
    return triage

@app.get("/patients/{patient_id}/timeline")
def patient_timeline(patient_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if not db.get(Patient, patient_id):
        raise HTTPException(404, "Patient not found")
    bookings = list(db.scalars(select(Booking).where(Booking.patient_id == patient_id).order_by(Booking.scheduled_at.desc())).all())
    triage = list(db.scalars(select(Triage).where(Triage.patient_id == patient_id).order_by(Triage.created_at.desc())).all())
    return {"bookings": [BookingOut.model_validate(x) for x in bookings], "triage": [TriageOut.model_validate(x) for x in triage]}

@app.get("/audit-logs")
def audit_logs(db: Session = Depends(get_db), user: User = Depends(current_user)):
    if user.role not in {Role.admin.value, Role.quality.value}:
        raise HTTPException(403, "Insufficient permission")
    logs = db.scalars(select(AuditLog).order_by(AuditLog.timestamp.desc()).limit(200)).all()
    return [{"user": x.user_email, "action": x.action, "entity": x.entity, "entity_id": x.entity_id, "timestamp": x.timestamp} for x in logs]
