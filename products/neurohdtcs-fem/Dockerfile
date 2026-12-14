FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neurohdtcs-fem/ /app/products/neurohdtcs-fem/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8335
EXPOSE 8335
CMD ["python", "products/neurohdtcs-fem/server.py"]
