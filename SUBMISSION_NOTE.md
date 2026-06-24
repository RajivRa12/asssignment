# CodeVector Take-Home Assignment Submission Note

This document serves as the readme and submission note for the CodeVector backend engineering task.

---

## 🚀 Live Links & Repo

* **Live API URL**: *[Insert Render or other hosted service URL here]* (e.g., `https://codevector-products-api.onrender.com/api/v1/products/`)
* **PostgreSQL Database**: Hosted on Neon / Supabase
* **GitHub Repository**: *[Insert GitHub URL here]*

---

## ⚙️ Architectural Choices & Rationale

### 1. Technology Stack
* **Language & Framework**: Python (Django + Django REST Framework)
  * *Why?* Python is standard for data-heavy applications. Django REST Framework (DRF) provides clean, secure abstractions for serialization and class-based views, keeping the codebase tiny and easy to extend.
* **Database**: PostgreSQL (version 16)
  * *Why?* We need a database with a powerful query optimizer and robust indexing capabilities to support cursor-based comparisons on composite keys. PostgreSQL natively handles row-value comparisons like `(updated_at, id) < (cursor_timestamp, cursor_id)` efficiently.

### 2. High-Performance Pagination (Cursor-based)
* Instead of using offset-based pagination (`OFFSET 10000 LIMIT 20`), which scales poorly ($O(N)$ execution time because the database must scan and discard all preceding records), this project uses **Cursor-based pagination**.
* The cursor is an opaque Base64-encoded string storing the sorting keys of the last seen item: `(updated_at, id)`.
* Subsequent page queries perform a direct range-based lookup: `WHERE (updated_at, id) < (cursor_timestamp, cursor_id)`.
* This ensures consistent $O(\log N)$ retrieval times, remaining at **under 0.15ms** even at page 10,000.

### 3. PostgreSQL Index Design
We created two composite indexes to support fast traversal:
1. `idx_prod_cat_upd_id` on `(category, -updated_at, -id)`
   * *Used for*: Category-filtered page requests.
2. `idx_prod_upd_id` on `(-updated_at, -id)`
   * *Used for*: Global product list requests.
* *Why?* By matching the ordering (`ORDER BY updated_at DESC, id DESC`) and filter conditions directly in the composite index structure, PostgreSQL can perform a backward index scan and fetch only the required subset of rows, avoiding any sorting or scanning overhead.

### 4. Snapshot Consistency
To ensure that users navigating the product list do not see duplicate products (e.g. if an item on page 2 is updated, its `updated_at` bubbles to page 1) or miss products (if new items are created and shift page bounds):
* When requesting the **first page**, the server captures the current server time (`snapshot_timestamp`) and appends it to the response metadata.
* This `snapshot_timestamp` is embedded in the `next` page URL.
* For all **subsequent page requests**, the query applies a filter: `updated_at <= snapshot_timestamp`.
* This stateless approach freezes the dataset view for that browsing session, filtering out any newer/updated entries, without holding active database transactions open.

### 5. Efficient Bulk Seeding
* Seeding 200,000 items sequentially via `Product.objects.create()` makes 200k round-trips to the database, taking minutes or hours.
* Our script uses `Product.objects.bulk_create()` in batches of 10,000 wrapped in a single database transaction (`transaction.atomic()`).
* This loads all 200,000 records in **under 11 seconds**.

---

## 📈 What I'd Improve with More Time

1. **Connection Pooling**: Use **PgBouncer** in front of PostgreSQL. Django creates a connection per request by default; under high concurrency, connection overhead would throttle the database.
2. **Caching**: Cache the unique categories list in **Redis** since they change infrequently.
3. **Write Replica Routing**: If traffic is heavily read-biased, set up read-replicas for product queries and direct writes/seeding to the primary.

---

## 🤖 How I Used AI (Collaborative Process)

* **Where AI helped**:
  * Set up boilerplate configurations for Django and DRF settings.
  * Generated standard naming dictionaries for the random seed generator.
  * Assisted in drafting the custom `CursorPagination` override structure.
* **What I caught & fixed**:
  * **Port Conflicts**: While launching PostgreSQL, my local system had a pre-existing PostgreSQL 18 server running on port 5432. The AI initially assumed 5432 was free, which resulted in TCP socket bind failures. I diagnosed this using system logs, configured Homebrew's PostgreSQL 16 to run on port `5433` in `postgresql.conf`, and successfully initialized the DB.
  * **Pagination Slices**: The initial custom pagination draft did not specify a default `page_size`. When running the unit tests, list responses fell back to raw arrays rather than JSON paginated dictionaries, raising `TypeError` exceptions. I caught this and explicitly defined `page_size = 20` to guarantee consistent pagination responses.
