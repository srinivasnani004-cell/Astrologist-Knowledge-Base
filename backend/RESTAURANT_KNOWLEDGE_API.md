# Restaurant Knowledge Base API Integration Guide

## 1. Project Overview

This API allows external applications to upload restaurant menu information and retrieve relevant restaurant knowledge using AI-powered semantic search.

**Technology:**
- FastAPI
- Supabase PostgreSQL
- Sentence Transformers
- 384-dimensional embeddings

## 2. API Base URL

**Development URL:**

`http://127.0.0.1:8000`

**Production URL:** Pending deployment.

The development URL is accessible only on the local machine. A public URL will be provided after deployment.

## 3. Authentication

**Authentication Type:** API Key

**Header Name:** `X-API-Key`

**External API Environment Variable:** `KNOWLEDGE_API_KEY`

A valid API key is required for restaurant JSON upload and external restaurant knowledge search.

The internal knowledge search endpoint uses a separate key:

`INTERNAL_KNOWLEDGE_API_KEY`

Do not publish API keys in documentation, source code, screenshots, or public messages.

API keys must be shared securely with authorized integrations.

## 4. Restaurant JSON Upload API

**Method:** POST

**Endpoint:**

`/api/v1/documents/upload-json`

**Content-Type:** `multipart/form-data`

**Authentication:** Required

**Request:**
- Header: `X-API-Key: <YOUR_API_KEY>`
- Form field: `file`
- File format: `.json`

**Sample cURL:**

```bash
curl -X POST \
  'http://127.0.0.1:8000/api/v1/documents/upload-json' \
  -H 'X-API-Key: <YOUR_API_KEY>' \
  -F 'file=@restaurant_menu.json;type=application/json'
```

**Successful Response:**

```json
{
  "message": "Restaurant JSON processed and saved successfully",
  "document_id": 12,
  "document_name": "Spice_Garden_Indian_Menu.json",
  "restaurant_name": "Spice Garden",
  "domain": "restaurant",
  "chunks_saved": 3,
  "embedding_dimensions": 384,
  "processing_status": "completed",
  "price_warning": "Menu prices are illustrative sample values and are not verified live restaurant prices."
}
```

## 5. External Restaurant Knowledge Search API

**Method:** POST

**Endpoint:**

`/api/v1/knowledge/restaurant/search`

**Content-Type:** `application/json`

**Authentication:** Required

**Request Header:**

`X-API-Key: <YOUR_API_KEY>`

**Request Body:**

```json
{
  "query": "What biryani items are available at Spice Garden?",
  "domain": "restaurant",
  "match_threshold": 0.3,
  "match_count": 5
}
```

**Request Fields:**

| Field | Type | Description |
|---|---|---|
| query | string | User's restaurant-related question |
| domain | string | Must be `restaurant` |
| match_threshold | float | Similarity threshold, default 0.30 |
| match_count | integer | Maximum number of matching chunks, default 5 |

**Successful Response Structure:**

```json
{
  "query": "What biryani items are available at Spice Garden?",
  "domain": "restaurant",
  "results_count": 3,
  "results": [
    {
      "id": 15,
      "document_id": 12,
      "chunk_text": "Restaurant menu information...",
      "similarity": 0.5461
    },
    {
      "id": 14,
      "document_id": 12,
      "chunk_text": "Restaurant details and menu information...",
      "similarity": 0.5038
    },
    {
      "id": 16,
      "document_id": 12,
      "chunk_text": "Desserts, beverages and catering information...",
      "similarity": 0.4105
    }
  ]
}
```

The above response is an example based on the previously verified internal restaurant search. Actual chunk text, result count, and similarity values depend on the search query and stored documents.

The `results` array contains matching restaurant knowledge chunks.

## 6. Internal Knowledge Search API

This endpoint is intended for internal application use.

**Method:** POST

**Endpoint:** `/api/v1/knowledge/search`

**Authentication:** Required

**API Key Environment Variable:** `INTERNAL_KNOWLEDGE_API_KEY`

This endpoint supports both `astrology` and `restaurant` domains.

External restaurant integrations should use the restaurant-only endpoint in Section 5.

## 7. Sample Restaurant JSON Format

```json
{
  "restaurant": {
    "name": "Sample Restaurant",
    "tagline": "Authentic Indian Cuisine",
    "location": {
      "city": "Vijayawada",
      "state": "Andhra Pradesh"
    },
    "opening_hours": {
      "days": "Daily",
      "opens": "11:00",
      "closes": "22:30"
    },
    "payment_methods": [
      "Cash",
      "UPI",
      "Debit Card",
      "Credit Card"
    ]
  },
  "currency": "INR",
  "items": [
    {
      "name": "Chicken Biryani",
      "category": "Biryanis",
      "price": 250,
      "description": "Aromatic chicken biryani"
    }
  ],
  "note": "Sample menu information for testing."
}
```

**Note:** Sample prices are illustrative and are not verified live restaurant prices.

## 8. Security Restrictions

- Both external restaurant endpoints require a valid `KNOWLEDGE_API_KEY`.
- Missing or invalid API key returns HTTP 401.
- External restaurant search is restricted to the restaurant domain.
- Astrology-domain requests through the restaurant-only endpoint return HTTP 403.
- Internal knowledge search uses a separate `INTERNAL_KNOWLEDGE_API_KEY`.
- Never share API credentials in public documentation.
- Rotate any API key that may have been exposed before production deployment.

## 9. Upload Testing Confirmation

**Test Document:** `Spice_Garden_Indian_Menu.json`

Latest successful upload:

- Document ID: 12
- Domain: restaurant
- Chunks saved: 3
- Embedding dimensions: 384
- Processing status: completed
- HTTP status: 200

The uploaded restaurant document is stored in the Supabase knowledge base.

## 10. Authentication and Search Test Results

| Test | Result |
|---|---|
| Upload without API key | Passed – 401 |
| Upload with valid API key | Passed – 200 |
| Internal restaurant knowledge search | Passed – 200 |
| Internal restaurant search after duplicate cleanup | Passed – 200 |
| External restaurant search endpoint | Pending separate verification |
| Astrology access restriction | Previously reported – 403 |

## 11. Database Verification and Cleanup

Duplicate restaurant documents were identified and cleaned up.

- Document ID 10: Deleted after backup
- Document ID 11: Deleted after backup
- Document ID 12: Retained
- Duplicate chunks: Deleted
- Backup tables created and verified

**Final restaurant document count:** 1

The Supabase function `match_document_chunks_by_domain` was also verified.

Its parameters are:

- `query_embedding`: vector
- `domain_filter`: text
- `match_threshold`: double precision
- `match_count`: integer

Its return fields are `id`, `document_id`, `chunk_text`, and `similarity`.

## 12. Deployment Status

API development and local testing are completed for the verified workflows.

The following activities remain before external production integration:

- Verify the external restaurant search endpoint separately.
- Complete production deployment.
- Configure production environment variables and API keys securely.
- Share the production API base URL and authorized credentials securely.

**Production URL:** Pending deployment.

The local development URL must not be used by external applications outside the developer's machine.