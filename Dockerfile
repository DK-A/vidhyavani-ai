FROM node:20-alpine AS fe
WORKDIR /fe
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/ ./backend/
COPY content/ ./content/
COPY scripts/check_content.py ./scripts/check_content.py
COPY --from=fe /fe/dist ./static
RUN python scripts/check_content.py || echo "content check reported issues (see above); unsigned languages stay hidden"
ENV PORT=3000
EXPOSE 3000
CMD ["sh", "-c", "uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-3000}"]
