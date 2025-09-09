import os
from dotenv import load_dotenv

load_dotenv('.env')

MONGODB_URI = os.getenv('MONGODB_URI')
ACCESS_TOKEN_EXPIRE_MINUTES = os.getenv('ACCESS_TOKEN_EXPIRE_MINUTES')
SECRET_KEY = os.getenv('SECRET_KEY')
ALGORITHM = os.getenv('ALGORITHM')