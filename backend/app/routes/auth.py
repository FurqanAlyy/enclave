"""Password accounts and revocable, opaque browser sessions."""
import hashlib
import hmac
import re
import secrets
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, field_validator
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.services.guests import is_guest, purge_workspace
from app.database import db
from app.utils.common import now

router = APIRouter(prefix='/api/auth')
COOKIE = 'docuvault_session'
LIFETIME = timedelta(days=7)
GUEST_LIFETIME = timedelta(hours=1)
ROUNDS = 600_000


class Credentials(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=1, max_length=256)

    @field_validator('email')
    @classmethod
    def normalize_email(cls, value):
        email = value.strip().casefold()
        if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email):
            raise ValueError('Enter a valid email address')
        return email


class NewPassword(Credentials):
    password: str = Field(min_length=12, max_length=256)


class Recovery(NewPassword):
    recovery_key: str = Field(min_length=1, max_length=128)


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def password_hash(password, salt):
    return hashlib.pbkdf2_hmac('sha256', password.encode(), salt, ROUNDS)


def new_credentials(password):
    salt = secrets.token_bytes(16)
    key = secrets.token_urlsafe(24)
    return {'salt': salt, 'password_hash': password_hash(password, salt),
            'recovery_hash': digest(key), 'version': secrets.token_hex(16)}, key


def limit_attempts(request, action):
    # Shared fixed windows expire from MongoDB automatically.
    moment = now()
    bucket = int(moment.timestamp()) // 900
    host = request.client.host if request.client else 'unknown'
    record = db().auth_limits.find_one_and_update(
        {'_id': f'{action}:{host}:{bucket}'},
        {'$inc': {'count': 1}, '$setOnInsert': {'expires': moment + timedelta(minutes=30)}},
        upsert=True, return_document=ReturnDocument.AFTER)
    if record['count'] > 40:
        raise HTTPException(429, 'Too many attempts. Try again in 15 minutes.')


def issue_session(account, request, response):
    end_guest_session(request)
    token = secrets.token_urlsafe(32)
    db().sessions.insert_one({'_id': digest(token), 'email': account['_id'],
                              'version': account['version'], 'expires': now() + LIFETIME})
    response.set_cookie(COOKIE, token, max_age=int(LIFETIME.total_seconds()), httponly=True,
                        secure=request.url.scheme == 'https', samesite='lax', path='/')
    return {'email': account['_id']}


def session_owner(request: Request):
    token = request.cookies.get(COOKIE)
    if token:
        session = db().sessions.find_one({'_id': digest(token), 'expires': {'$gt': now()}})
        if session and is_guest(session.get("guest_owner")):
            return session["guest_owner"]
        if session and db().accounts.find_one({'_id': session['email'], 'version': session['version']}, {'_id': 1}):
            return session['email']
    return None


def current_user(request: Request):
    email = session_owner(request)
    if email is None:
        raise HTTPException(401, 'Sign in to open your workspace.')
    return email


User = Annotated[str, Depends(current_user)]


def end_guest_session(request):
    token = request.cookies.get(COOKIE)
    if token:
        ended = db().sessions.find_one_and_delete({'_id': digest(token), 'guest_owner': {'$exists': True}})
        if ended:
            purge_workspace(db(), ended['guest_owner'])


def identity(owner):
    return {'email': None, 'guest': True} if is_guest(owner) else {'email': owner}


@router.post('/guest')
def start_guest(request: Request, response: Response):
    existing = session_owner(request)
    if existing:
        return identity(existing)
    limit_attempts(request, 'guest')
    owner = 'guest/' + secrets.token_hex(16)
    token = secrets.token_urlsafe(32)
    db().sessions.insert_one({'_id': digest(token), 'guest_owner': owner, 'expires': now() + GUEST_LIFETIME})
    response.set_cookie(COOKIE, token, httponly=True, secure=request.url.scheme == 'https', samesite='lax', path='/')
    return identity(owner)


@router.post('/signup', status_code=201)
def signup(data: NewPassword, request: Request, response: Response):
    limit_attempts(request, 'signup')
    fields, key = new_credentials(data.password)
    account = {'_id': data.email, **fields}
    try:
        db().accounts.insert_one(account)
    except DuplicateKeyError:
        raise HTTPException(409, 'An account already uses this email. Sign in or recover your account.')
    return {**issue_session(account, request, response), 'recovery_key': key}


@router.post('/signin')
def signin(data: Credentials, request: Request, response: Response):
    limit_attempts(request, 'signin')
    account = db().accounts.find_one({'_id': data.email})
    candidate = password_hash(data.password, account['salt'] if account else bytes(16))
    if not account or not hmac.compare_digest(candidate, account['password_hash']):
        raise HTTPException(401, 'Email or password is incorrect.')
    return issue_session(account, request, response)


@router.get('/session')
def session(request: Request):
    return identity(session_owner(request))


@router.get('/me')
def me(user: User):
    return identity(user)


@router.post('/recover')
def recover(data: Recovery, request: Request, response: Response):
    limit_attempts(request, 'recover')
    fields, key = new_credentials(data.password)
    account = db().accounts.find_one_and_update(
        {'_id': data.email, 'recovery_hash': digest(data.recovery_key.strip())},
        {'$set': fields}, return_document=ReturnDocument.AFTER)
    if not account:
        raise HTTPException(400, 'Email or recovery key is incorrect.')
    return {**issue_session(account, request, response), 'recovery_key': key}


@router.post('/signout')
def signout(request: Request, response: Response):
    token = request.cookies.get(COOKIE)
    if token:
        end_guest_session(request)
        db().sessions.delete_one({'_id': digest(token)})
    response.delete_cookie(COOKIE, path='/')
    return {'signed_out': True}
