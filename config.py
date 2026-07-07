import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'a-hard-to-guess-string'
    
    # Path for storing uploaded product images
    UPLOAD_FOLDER = 'app/static/uploads'
    
    # Oracle Database Credentials
    ORACLE_USER = os.environ.get('ORACLE_USER', 'C##MINIMART')
    ORACLE_PASSWORD = os.environ.get('ORACLE_PASSWORD', '123')
    # DSN (Data Source Name) format: 'hostname:port/service_name'
    ORACLE_DSN = os.environ.get('ORACLE_DSN', 'localhost/FREE')

config = {
    'default': Config
}
