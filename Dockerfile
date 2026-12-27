FROM python:3.12-slim
WORKDIR /app
RUN pip install qrcode pyotp --no-cache-dir "Flask>=3.1.2,<4" "gunicorn>=26.2,<27"
COPY app.py passwords.py ./
COPY templates templates
COPY static static
ENV STORE=/data PYTHONDONTWRITEBYTECODE=1
USER 14567:14567
CMD ["gunicorn","--no-control-socket","--keep-alive","30","--threads","6","--timeout","300","--bind","0.0.0.0:8443","--certfile","/tls/fullchain.pem","--keyfile","/tls/privkey.pem","app:app"]
