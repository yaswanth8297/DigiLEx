# DigiLEx Data Model (ER Diagram)

Matches the 11 SQLAlchemy 2 tables in `backend/app/models/entities.py` and Alembic migrations `0001`–`0003`.

```mermaid
erDiagram
  users ||--o{ documents : owns
  users ||--o{ chats : starts
  documents ||--o{ document_pages : contains
  documents ||--o{ clauses : segmented_into
  documents ||--o{ analyses : analyzed_as
  documents ||--o{ deadlines : produces
  documents ||--o{ chats : discussed_in
  documents ||--o{ jobs : tracked_by
  chats ||--o{ messages : contains

  users {
    string id PK
    string email UK
    string password_hash
    string language
    string text_size
    datetime created_at
  }

  documents {
    string id PK
    string user_id FK
    string title
    string doc_type
    string language
    string case_id
    string file_path
    string status
    float ocr_confidence
    datetime created_at
  }

  document_pages {
    string id PK
    string document_id FK
    int page_no
    text text
    text masked_text
  }

  clauses {
    string id PK
    string document_id FK
    int page_no
    string clause_no
    text text
    string risk_level
    text risk_reason
    text summary
    vector_1024 embedding
  }

  analyses {
    string id PK
    string document_id FK
    json summary_json
    json fields_json
    string language
    string model
    datetime created_at
  }

  deadlines {
    string id PK
    string document_id FK
    string title
    date due_date
    text base_text
    boolean confirmed
    boolean reminder_sent
  }

  chats {
    string id PK
    string document_id FK
    string user_id FK
    datetime created_at
  }

  messages {
    string id PK
    string chat_id FK
    string role
    text text
    string language
    json sources_json
    string feedback
    datetime created_at
  }

  law_chunks {
    string id PK
    string law_name
    string section
    text text
    string source_url
    vector_1024 embedding
  }

  content_items {
    string id PK
    string kind
    string language
    json data_json
  }

  jobs {
    string id PK
    string document_id FK
    string step
    string status
    text error
    datetime updated_at
  }
```
