1) Objectifs

n8n pour ingestion documentaires → embeddings → RAG (Q/A). Intégrations Kafka/webhooks, déploiement Kubernetes, observabilité.

2) Architecture
Docs → Ingestion → Chunk → Embed → Vector Store (pgvector/FAISS)
Question → Retrieve (top-k) → LLM → Response
Orchestration: n8n workflows (JSON export)
Integrations: Kafka, Webhooks
Observabilité: Prometheus + Grafana
IaC: Terraform

3) Démarrage
docker compose up -d
open http://localhost:5678
# Importer workflows/*.json

4) KPIs

Latence P95, coût/1k requêtes, taux “réponse trouvée”.
Journaliser top-k & score pour amélioration continue.

5) Sécurité

API keys externes, quotas, logs anonymisés, purge PII.

6) Troubleshooting

LLM timeout → augmenter retries/backoff.

Top-k faible → améliorer chunking/overlap.
