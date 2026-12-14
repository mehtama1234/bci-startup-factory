FROM python:3.12-slim
WORKDIR /app
COPY packages/ /app/packages/
COPY server/ /app/server/
COPY products/_shared_saas.py /app/products/_shared_saas.py
COPY products/neurotms-clinic/ /app/products/neurotms-clinic/
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8325
EXPOSE 8325
CMD ["python", "products/neurotms-clinic/server.py"]
