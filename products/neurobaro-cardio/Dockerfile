FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neurobaro-cardio/ /app/products/neurobaro-cardio/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8331
EXPOSE 8331
CMD ["python", "products/neurobaro-cardio/server.py"]
