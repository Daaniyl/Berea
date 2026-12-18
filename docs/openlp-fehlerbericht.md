# Entwurf: Fehlerbericht an das OpenLP-Team

> Zum Einreichen unter https://gitlab.com/openlp/openlp/-/issues (auf Englisch, wie im OpenLP-Projekt üblich).
> Erst einreichen, wenn wir den Absturz auch auf einem normalen PC mit Bildschirm nachvollzogen haben.

---

**Title:** API v2 `POST /api/v2/plugins/<plugin>/add` creates Qt widgets outside the GUI thread (crash)

**Version:** 3.1.8 and current `master` (same code)

**Description**

`POST /api/v2/plugins/bibles/add` with a valid reference (e.g. `{"id": "John 3:16"}`) crashes OpenLP
with a segmentation fault in our tests. `POST /api/v2/plugins/bibles/live` with the same body works.

**Cause (as far as we can tell)**

In `openlp/core/api/versions/v2/plugins.py`, `add()` calls
`plugin.media_item.create_item_from_id(item_id)` directly in the web server thread.
For bibles, `create_item_from_id()` → `build_list_widget_items()` creates `QtWidgets.QListWidgetItem`
objects, i.e. Qt widgets are created outside the GUI thread. Only afterwards the
`<plugin>_add_to_service` signal is emitted.

`live()` instead emits `<plugin>_go_live` with the raw id, and `create_item_from_id()` runs in the
GUI thread inside the slot — which is why `live` is stable.

**Steps to reproduce**

1. Enable the remote API, import any bible, select it as primary bible.
2. `curl -X POST -H "Content-Type: application/json" -d '{"id":"John 3:16"}' http://127.0.0.1:4316/api/v2/plugins/bibles/add`
3. OpenLP terminates (exit code 139 / SIGSEGV).

**Verification**

Moving the `add()` work into the GUI thread (emitting a signal that calls the original `add()` in the
main thread) makes the request succeed reliably: the item appears in the service list.

**Suggested fix**

Do the `create_item_from_id()` call inside the `add_to_service` slot (GUI thread), like `go_live`
does, e.g. emit `[item_id, True]` and let `add_to_service_remote` call `create_item_from_id()`.

**Environment of our test:** Linux, Python 3.12, PySide6 6.12, `QT_QPA_PLATFORM=offscreen`.
(Behaviour on Windows/macOS with a real display not yet confirmed.)
