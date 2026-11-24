# P47 source and permission audit v1

Official selected-field OpenAlex works metadata is separated from constructed commission, policy and event. The successful query pages are original HTTP response bytes; hits.csv is a projection with query/page/results-index lineage. Raw assets are not edited. Complete pages are checked against reported counts, but this is a query-specific harvest, not the entire scholarly field or an atomic global snapshot.

Current official access overview explicitly states that the data itself is free and open under CC0. Its original bytes and hash are in sources/batch05/P47/access_current.md and source_manifest_v1.json. The official documentation repository README corroborates CC0 but its older no-authentication guidance is not adopted. Current paging documentation explains unauthenticated first cursor page, later cursor 401, and supported basic paging below 10,000 records; these failures and the successful basic pages are retained. per-page=200 is currently accepted legacy behavior, acknowledged as deprecated by the docs; this frozen response does not depend on future API behavior.

The guessed license endpoint returned HTTP 200 with an unrelated how-to index. It is NOT permission evidence. Several guessed Markdown routes returned 404; their bodies are retained as failures and NOT treated as terms. None of those site pages, navigation or branding is delivered.

Metadata-only internal evaluation, training and redistribution are supported by the CC0 statement. This does not license paper abstracts/full texts or grant rights over the complete benchmark package, base image, fonts or office software. Whole-package training and public redistribution remain pending; internal author calibration is the only performed use. The locally constructed commission and event are explicitly labelled, not represented as real client/OpenAlex communications.

Legacy main Q60/Q66 provided research-workflow ideas (real sample revision, archive actual draft, synchronize prose) and current P04 provided the trusted root stage setup pattern. No legacy raw asset or historical model result is copied into current evidence, and no global slot is changed.
