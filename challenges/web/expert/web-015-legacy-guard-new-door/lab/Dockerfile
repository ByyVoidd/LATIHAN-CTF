FROM python:3.12-alpine
WORKDIR /app
COPY app.py /app/app.py
RUN adduser -D -u 10001 lab     && mkdir -p /srv/secret /srv/uploads     && chown -R lab:lab /app /srv/secret /srv/uploads
USER lab
EXPOSE 8080
ENV PYTHONDONTWRITEBYTECODE=1     PYTHONUNBUFFERED=1
CMD ["python", "-u", "/app/app.py"]
