FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neuroseizure-guard/ /app/products/neuroseizure-guard/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8333
EXPOSE 8333
CMD ["python", "products/neuroseizure-guard/server.py"]
