FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends fonts-noto-core clamav clamav-freshclam tesseract-ocr-eng tesseract-ocr-ben tesseract-ocr util-linux && rm -rf /var/lib/apt/lists/*
COPY requirements.txt requirements-deploy.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-deploy.txt && groupadd -g 10001 vision && useradd -u 10001 -g vision -M vision && mkdir /data && chown vision:vision /data
RUN chown -R vision:vision /var/lib/clamav && sed -i '/^DatabaseOwner /d; /^UpdateLogFile /d' /etc/clamav/freshclam.conf
COPY *.py ./
COPY SKILL.md ./
COPY apps ./apps
COPY backend ./backend
COPY database ./database
COPY workers ./workers
COPY private_ai ./private_ai
COPY security ./security
COPY automation ./automation
COPY multimedia ./multimedia
USER vision
ENV VISION_DB=/data/vision.db
EXPOSE 8000
CMD ["gunicorn","--bind","0.0.0.0:8000","--workers","1","--threads","4","--timeout","180","--access-logfile","-","--error-logfile","-","app:app"]
