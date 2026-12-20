# Architecture

```mermaid
flowchart LR
  subgraph Users
    T[Teacher]
    S[Student]
    P[Parent - phone]
  end

  T & S & P --> CF[Amazon CloudFront]
  CF --> SB[(S3 site bucket<br/>Vite React build)]

  T & S & P -- JSON over HTTPS --> API[API Gateway<br/>HTTP API]

  subgraph Lambdas[AWS Lambda - Python 3.12]
    R[rooms / activity]
    M[marks<br/>upload CSV]
    U[updates<br/>approve / reject / redraft]
    PF[parent feed<br/>approved only]
    D[doubts]
    I[insights]
  end

  API --> R & M & U & PF & D & I

  M -- Progress Agent --> BR[Amazon Bedrock<br/>Converse API]
  U -- redraft --> BR
  D -- Doubt Agent --> BR
  I -- Insights Agent --> BR

  U -- voice note on approve --> PO[Amazon Polly<br/>Hindi / English]
  PO --> AB[(S3 audio bucket<br/>private)]
  PF -- presigned URL --> AB

  R & M & U & PF & D & I --> DDB[(DynamoDB<br/>single table)]
```

## Approval gate (the core safety rule)

```mermaid
sequenceDiagram
  participant T as Teacher
  participant API as API + Lambda
  participant BR as Bedrock (Progress Agent)
  participant DB as DynamoDB
  participant P as Parent

  T->>API: POST /tests (marks CSV)
  API->>DB: store TEST items
  API->>BR: draft update per student (parallel)
  BR-->>API: draft text (en / hi)
  API->>DB: UPDATE status=pending
  P->>API: GET /parent/{id}/feed
  API-->>P: nothing new (pending is filtered out server-side)
  T->>API: POST /updates/{id}/approve {finalText, approvedBy}
  API->>API: check approvedBy is the room's teacher
  API->>DB: status=approved, approvedBy, finalText
  P->>API: GET /parent/{id}/feed
  API-->>P: approved update only (finalText, approvedByName)
```

## Data model (DynamoDB single table, PK = `ROOM#<roomId>`)

| SK | Attributes |
|---|---|
| `META` | name, subject, teacherId |
| `MEMBER#<userId>` | role (teacher\|student\|parent), name, childId + lang (parents) |
| `TEST#<testId>#STUDENT#<id>` | testName, date, score, maxScore, topicScores |
| `UPDATE#<updateId>` | studentId, draftText, finalText, lang, status, approvedBy, approvedAt, audioKey? |
| `DOUBT#<doubtId>` | studentId, question, answer, topic, stage (hint\|solution), turns |
| `ACTIVITY#<ts>#<id>` | actor (agent\|user), actorName, action, refId |
| `INSIGHT#LATEST` | summary, stuckTopics[], source (ai\|fallback), generatedAt |
