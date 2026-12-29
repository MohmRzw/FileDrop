FROM python:3.15-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && pip check
COPY app.py transfers.py updates.py passwords.py ./
COPY templates templates
COPY static static
ENV STORE=/data PYTHONDONTWRITEBYTECODE=1
USER 14567:14567
CMD ["gunicorn","--no-control-socket","--keep-alive","30","--threads","6","--timeout","300","--bind","0.0.0.0:8443","--certfile","/tls/fullchain.pem","--keyfile","/tls/privkey.pem","app:app"]
