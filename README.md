# 💰 Financial Advisor Chatbot — RAG System (Full-Stack + Docker + Gemini + OpenSearch)

This project is a full-stack implementation of an AI-powered Financial Advisor Chatbot capable of analyzing and answering questions about NASDAQ companies by retrieving information from SEC 10-K annual reports.
It uses a hybrid RAG system with OpenSearch, vector embeddings, and the Gemini Flash 2.5 model, deployed in a fully containerized environment using Docker Compose.

## 🏗️ Architecture

### Tech Stack

**Frontend:**
- Next.js 14 (App Router)
- React 18
- TypeScript
- TailwindCSS v3
- Zustand (State Management)
- Axios
- Lucide Icons

**Backend:**
- FastAPI
- PostgreSQL 16
- SQLAlchemy 1.4
- JWT Authentication
- bcrypt
- Python 3.10 (Docker)
- Python 3.12 (local)

**Data Pipeline:**
- AWS S3 integration
- PDF parsing (pypdf, pdfminer.six)
- Text chunking with overlap
- JSONL data format

**Infrastructure:**
- Docker & Docker Compose
- PostgreSQL persistent volumes
- Adminer (Database UI)

## 📁 Project Structure

```
financial-advisor-chatbot/
├── apps/
│   ├── api/                    # FastAPI Backend
│   │   ├── src/
│   │   │   ├── main.py        # Application entry point
│   │   │   ├── auth.py        # Authentication endpoints
│   │   │   ├── chats.py       # Chat/conversation endpoints
│   │   │   ├── models.py      # SQLAlchemy models
│   │   │   ├── security.py    # JWT & password hashing
│   │   │   └── db.py          # Database configuration
│   │   │   │
│   │   │   ├── agents/                   # RAG hybrid agent
│   │   │   │   ├── hybrid_agent.py       # Main hybrid RAG agent (Gemini)
│   │   │   │   ├── retriever_tool.py     # Tool for retrieving company docs
│   │   │   │   └── company_map.csv       # Company → ticker mapping
│   │   │   │
│   │   │   ├── retrievers/               # Search layer
│   │   │   │   └── opensearch_retriever.py   # Hybrid search (BM25 + vectors)
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   └── web/                    # Next.js Frontend
│       ├── src/
│       │   ├── app/           # App router pages
│       │   ├── components/    # React components
│       │   ├── contexts/      # React contexts (Theme)
│       │   ├── lib/           # API client & utilities
│       │   └── store/         # Zustand stores
│       ├── Dockerfile
│       └── package.json
├── data-pipeline/              # RAG Data Pipeline
│   ├── ingest/
│   │   ├── s3_download.py     # Download PDFs from S3
│   │   ├── pdf_parse.py       # Extract text from PDFs
│   │   └── chunk_text.py      # Create text chunks for RAG
│   └── requirements.txt
├── data/
│   ├── raw/                   # Downloaded PDF files
│   ├── interim/               # Parsed pages (JSONL)
│   └── processed/             # Text chunks (JSONL)
├── configs/
│   ├── env.example           # Environment variables template
│   └── rag.yaml              # RAG configuration (future)
├── deploy/
│   └── docker-compose.yml    # Docker orchestration
├── scripts/
│   └── smoke_test.sh         # Smoke tests
└── Makefile                  # Common commands
```

## 🚀 Quick Start

### Using Docker (Recommended)

```bash
# 1. Clone the repository
git clone <repo-url>
cd financial-advisor-chatbot/deploy

# 2. Start all services
docker compose up --build -d

# 3. Access the application
# Frontend:    http://localhost:3000
# API:         http://localhost:8000
# API Docs:    http://localhost:8000/docs
# Adminer:     http://localhost:8080
```

### Using Makefile

```bash
# Start development environment
make dev

# Run tests
make test

# Format code
make fmt
```

### Local Development

#### Backend (API)

```bash
cd apps/api

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp ../../configs/env.example .env.backend

# Run server
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend (Web)

```bash
cd apps/web

# Install dependencies
npm install

# Run development server
npm run dev

# The app will be available at http://localhost:3000
```

#### Data Pipeline

```bash
cd data-pipeline

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run pipeline steps (see Data Pipeline section below)
```

## 📊 Data Pipeline

The data pipeline processes financial documents (annual reports, 10-Ks, etc.) for RAG-based question answering.

### Pipeline Architecture

```
┌─────────────┐      ┌───────────────┐      ┌──────────────┐      ┌────────────────────┐      ┌────────────────┐
│   Raw PDF   │ ───> │   PDF Parser  │ ───> │   Chunking    │ ──> │   Embedding Model  │ ───> │   OpenSearch   │
│   Files     │      │ (Pages .jsonl)│      │(Chunks .jsonl)│     │ (Vectors .jsonl)   │      │  (Hybrid Index)│
└─────────────┘      └───────────────┘      └──────────────┘      └────────────────────┘      └────────────────┘
   Step 1                Step 2                   Step 3                    Step 4                  Step 5

```

### Step 1: Download PDFs from S3

Downloads NASDAQ annual reports from a public S3 bucket.

```bash
cd data-pipeline/ingest

# Download 10 PDFs (default)
python s3_download.py

# Download specific number of files
python s3_download.py --limit 40
```

**Configuration via environment variables:**
- `AWS_S3_BUCKET`: S3 bucket name (default: `anyoneai-datasets`)
- `AWS_S3_PREFIX`: Prefix/folder path (default: `nasdaq_annual_reports/`)

**Output:** PDF files in `data/raw/`

### Step 2: Parse PDFs

Extracts text from PDFs and saves as JSONL (one line per page).

```bash
cd data-pipeline/ingest

# Parse PDFs
python pdf_parse.py

# Parse specific number of documents
python pdf_parse.py --input data/raw --out data/interim --max_docs 40
```

**Features:**
- **Dual PDF parsing:** Uses `pypdf` with fallback to `pdfminer.six`
- **Metadata extraction:** Automatically extracts ticker symbols and years from filenames
- **Page-level granularity:** Each page stored separately for fine-grained retrieval

**Output format (`data/interim/<doc_slug>/pages.jsonl`):**

```json
{
  "doc_id": "NASDAQ_AAPL_2020",
  "page": 1,
  "text": "Apple Inc. Form 10-K for the fiscal year ended...",
  "meta": {
    "ticker": "AAPL",
    "year": 2020,
    "source_path": "data/raw/NASDAQ_AAPL_2020.pdf"
  }
}

```

### Step 3: Create Text Chunks

Creates overlapping text chunks optimized for RAG retrieval.

```bash
cd data-pipeline/ingest

# Create chunks with default parameters
python chunk_text.py

# Custom chunk size and overlap
python chunk_text.py --chunk_size 1000 --overlap 150
```

**Parameters:**
- `--chunk_size`: Target tokens per chunk (default: 1000)
- `--overlap`: Overlapping tokens between chunks (default: 150)
- `--input`: Input directory (default: `data/interim`)
- `--output`: Output file (default: `data/processed/chunks.jsonl`)

**Chunking Strategy:**
- **Sliding window:** Moves across pages with configurable overlap
- **Token-based:** Uses word count as token approximation
- **Preserves context:** Maintains document metadata in each chunk

**Output format (`data/processed/chunks.jsonl`):**

```json
{
  "chunk_id": "AAPL_2020_1_5",
  "text": "Combined content from pages 1–5...",
  "meta": {
    "ticker": "AAPL",
    "year": 2020,
    "page_start": 1,
    "page_end": 5,
    "source_path": "data/raw/NASDAQ_AAPL_2020.pdf"
  }
}
```

### Step 4: Generate Embeddings

Generate Embeddings useing the BAAI/bge-large-en-v1.5 embedding model

```bash
cd data-pipeline/embed

# Generate Embeddings with embedding model
python generate_embeddings.py
```

Output file:
data/processed/chunks_with_vecs.jsonl

```json
{
  "chunk_id": "AAPL_2020_1_5",
  "text": "...",
  "embedding": [0.123, -0.284, ...],
  "meta": {...}
}
```

### Step 5: Index in OpenSearch

```bash
docker exec -it <api-container> bash
python data-pipeline/index/opensearch_index.py --reindex
```

Creates or updates index:

   nasdaq_rag

   Includes fields:

    title
    text
    metadata
    BM25 text
    vector field (embedding)
    KNN search


### Pipeline Metrics Example

```bash
[pdf_parse] Parsed 38 PDF files.
[chunk_text] Produced 4,382 chunks.
[generate_embeddings] Generated vectors @ ~115it/s.
[opensearch_index] Indexed 4,382 documents → nasdaq_rag
```

## 🔑 Key Features

### ✅ Implemented

**Authentication & Security**
- Secure user registration & login
- JWT-based authentication (access + refresh tokens)
- Password hashing using bcrypt
- Automatic session persistence via localStorage
- Fully protected API endpoints

**RAG-Powered Financial Assistant**
- Hybrid Retrieval (BM25 + Vector Search)
- OpenSearch 2.15 with KNN & BM25 fusion
- Text embeddings generated with BAAI/BGE-Large v1.5
- Document metadata filtering (ticker, year)
- Structured tool invocation (search_company_reports)
- Source citations with document fragments
- Deterministic, context-aware responses

**Data Pipeline**
- PDF ingestion (local or S3)
- Dual-engine PDF parsing (PyPDF + PDFMiner fallback)
- Page-level JSONL extraction
- Chunking with sliding-window overlap
- Vector embedding generation (1024D)
- OpenSearch indexing (nasdaq_rag)
- ~4.3K documents indexed and searchable in Docker

**Modern Chat Interface**
- 📱 **Responsive Design:** Mobile-first with collapsible sidebar
- 🌓 **Dark Mode:** Toggle between light/dark themes
- 💬 **Real-time Chat:** Instant message rendering with Markdown support
- ⚡ **Loading States:** Visual feedback for ongoing operations
- 🎨 **Modern UI:** Beautiful gradient backgrounds and smooth animations

**Conversation Management**
- Unlimited conversations
- PostgreSQL-backed persistent message history
- Auto-generated conversation titles
- Rename & delete conversations
- Real-time conversation switching
- Smooth state management via Zustand

**Database Layer**
- PostgreSQL 16 with SQLAlchemy ORM
- Automatic schema migrations
- Optimized indexes for fast queries
- Cascading deletes for data integrity
- JSONB support for metadata

### 🔮 Coming Soon

- [ ] Incremental indexing (process only new PDFs)
- [ ] Improved UI for source citations (expand/collapse)
- [ ] Charts and visualizations
- [ ] Export conversations (PDF/Markdown)
- [ ] Real-time notifications
- [ ] Multi-language support

## 🔐 Security

- ✅ Passwords hashed with bcrypt (72-byte limit handled)
- ✅ JWT tokens with configurable expiration
- ✅ Input validation with Pydantic
- ✅ CORS properly configured
- ✅ Environment variables for secrets
- ✅ SQL injection protected (SQLAlchemy ORM)
- ✅ XSS protection in React
- ✅ HTTPS ready (configure reverse proxy)

## 📊 Database Schema

```sql
-- Users table
CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  email VARCHAR(255) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Conversations table
CREATE TABLE conversations (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title VARCHAR(255) DEFAULT 'Nueva conversación',
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Messages table
CREATE TABLE messages (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
  role VARCHAR(20) NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
  content TEXT NOT NULL,
  meta JSONB DEFAULT '{}',
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_conversations_user_id ON conversations(user_id);
CREATE INDEX idx_conversations_updated_at ON conversations(updated_at DESC);
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX idx_messages_created_at ON messages(created_at);
```

## 🛠️ Useful Commands

### Docker

```bash
# Start all services
docker-compose -f deploy/docker-compose.yml up -d

# View logs
docker-compose -f deploy/docker-compose.yml logs -f

# View specific service logs
docker-compose -f deploy/docker-compose.yml logs -f web
docker-compose -f deploy/docker-compose.yml logs -f api

# Rebuild services
docker-compose -f deploy/docker-compose.yml up --build

# Stop services
docker-compose -f deploy/docker-compose.yml down

# Clean volumes (⚠️ deletes database!)
docker-compose -f deploy/docker-compose.yml down -v

# Access database shell
docker-compose -f deploy/docker-compose.yml exec db psql -U app -d chatbot
```

### Development

```bash
# Format code
make fmt

# Run tests (when available)
make test

# Run smoke tests
./scripts/smoke_test.sh

# Check API health
curl http://localhost:8000/health
```

### Data Pipeline

```bash
# Full pipeline run
cd data-pipeline/ingest
python s3_download.py --limit 40
python pdf_parse.py --max_docs 40
python chunk_text.py --chunk_size 1000 --overlap 150

# Check processed data
head -n 5 ../../data/processed/chunks.jsonl | jq .
```

## 🌍 Environment Variables

### Backend (API)

Create `.env` file in `apps/api/`:

```env
# Database
DATABASE_URL=postgresql+psycopg2://app:app@db:5432/chatbot

# JWT Configuration
JWT_SECRET=changeme-super-secret-key-min-32-chars
JWT_ALG=HS256
JWT_ACCESS_TTL_MIN=30
JWT_REFRESH_TTL_DAYS=7

# CORS (optional)
CORS_ORIGINS=http://localhost:3000,http://localhost:8000
```

### Frontend (Web)

Create `.env.local` file in `apps/web/`:

```env
# API URL
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### Data Pipeline

```env
# AWS S3 Configuration (optional, has defaults)
AWS_S3_BUCKET=anyoneai-datasets
AWS_S3_PREFIX=nasdaq_annual_reports/

# AWS Credentials (if accessing private buckets)
AWS_ACCESS_KEY_ID=your_key_id
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
```

## 📖 API Documentation

### Authentication Endpoints

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/auth/register` | Register new user | No |
| POST | `/auth/login` | Login with credentials | No |
| POST | `/auth/refresh` | Refresh access token | Yes (refresh token) |

**Example: Register**

```bash
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"securepass123"}'
```

**Response:**

```json
{
  "access_token": "eyJhbGc...",
  "refresh_token": "eyJhbGc..."
}
```

### Conversation Endpoints

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/chats/` | List all conversations | Yes |
| POST | `/chats/` | Create new conversation | Yes |
| GET | `/chats/{id}/messages` | Get conversation messages | Yes |
| POST | `/chats/{id}/ask` | Send message to conversation | Yes |
| PUT | `/chats/{id}` | Update conversation title | Yes |
| DELETE | `/chats/{id}` | Delete conversation | Yes |

**Example: Create Conversation**

```bash
curl -X POST http://localhost:8000/chats/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Investment Strategies"}'
```

**Example: Send Message**

```bash
curl -X POST http://localhost:8000/chats/{conversation_id}/ask \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"content":"What are the best investment strategies for 2024?"}'
```

### Health Check

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Service health status |
| GET | `/docs` | Interactive API documentation (Swagger UI) |
| GET | `/redoc` | API documentation (ReDoc) |

## 🎨 UI/UX Features

### Responsive Design

- **Desktop:** Full sidebar always visible
- **Tablet:** Collapsible sidebar with smooth transitions
- **Mobile:** Hamburger menu with overlay backdrop

### Dark Mode

Toggle between light and dark themes with a single click. Theme preference is persisted in localStorage.

### Loading States

- **Message sending:** Loading spinner while waiting for response
- **Conversation loading:** Skeleton loaders for smooth UX
- **Optimistic updates:** Immediate UI feedback before server confirmation

### Accessibility

- Semantic HTML
- ARIA labels on interactive elements
- Keyboard navigation support
- High contrast ratios (WCAG AA compliant)

## 🤝 Contributing

We welcome contributions! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'feat: add some amazing feature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

### Commit Convention

We use [Conventional Commits](https://www.conventionalcommits.org/):

- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation changes
- `chore:` Maintenance tasks
- `refactor:` Code refactoring
- `test:` Adding tests

### Code Style

- **Python:** Black formatter, type hints encouraged
- **TypeScript/React:** ESLint + Prettier
- **Git:** Feature branch workflow

## 🙏 Acknowledgments

- **FastAPI** for the excellent Python web framework
- **Next.js** for the amazing developer experience
- **TailwindCSS** for beautiful, utility-first styling
- **PostgreSQL** for robust data persistence
- **AnyoneAI** for the financial datasets
