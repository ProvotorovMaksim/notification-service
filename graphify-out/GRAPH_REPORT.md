# Graph Report - notification-service  (2026-11-12)

## Corpus Check
- В структурный анализ включено файлов исходного кода: 5. Сторонние зависимости, документация и файлы окружения исключены.

## Summary
- 31 nodes · 44 edges · 5 communities (1 shown, 4 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 2 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- mail.py
- main.py
- kafka_consumer.py
- settings.py
- aiohttp

## God Nodes (most connected - your core abstractions)
1. `notify()` - 4 edges
2. `start_consuming()` - 4 edges
3. `Settings` - 3 edges
4. `send_email()` - 3 edges
5. `process_message()` - 3 edges
6. `safe_deserializer()` - 3 edges
7. `send_alert()` - 3 edges
8. `send_alert()` - 2 edges
9. `send_alert()` - 2 edges
10. `Config` - 1 edges

## Surprising Connections (you probably didn't know these)
- `notify()` --calls--> `start_consuming()`  [INFERRED]
  main.py → kafka_consumer.py

## Import Cycles
- None detected.

## Communities (5 total, 4 thin omitted)

### Community 2 - "kafka_consumer.py"
Cohesion: 0.48
Nodes (4): process_message(), safe_deserializer(), send_alert(), start_consuming()

## Knowledge Gaps
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `notify()` connect `main.py` to `kafka_consumer.py`?**
  _High betweenness centrality (0.091) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `start_consuming()` (e.g. with `safe_deserializer()` and `notify()`) actually correct?**
  _`start_consuming()` has 2 INFERRED edges - model-reasoned connections that need verification._