# Se construye desde edge/src: el render de la nube y el de respaldo son el mismo código (D40).
FROM python:3.13-slim-trixie
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir "awslambdaric==3.*" "boto3==1.*"
WORKDIR /app
COPY edge/render edge/render
ENTRYPOINT ["python", "-m", "awslambdaric"]
CMD ["edge.render.aws_lambda.handler"]
