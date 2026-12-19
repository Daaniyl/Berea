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

---

# Zweiter Bericht: gleichzeitige Bibelsuchen

> Gefunden beim Test in einer Gemeinde (Windows, OpenLP 3.1). Hier mit OpenLP 3.1.8 (PyQt5) unter Linux
> nachgestellt. Berea schickt seit Version 0.9.2 nur noch eine Anfrage auf einmal, der Fehler in OpenLP besteht aber weiter.

**Title:** API v2: concurrent `GET /api/v2/plugins/bibles/search` requests crash OpenLP 3.1.x

**Version:** 3.1.8 (PyQt5). Current `master` (PySide6) did not crash in the same test.

**Steps to reproduce**

1. Start OpenLP 3.1.8 with a bible and the remote API enabled.
2. Send `GET /api/v2/plugins/bibles/search?text=...` from three clients at the same time (e.g. three threads,
   each searching chapter 1 of every book).

**Result:** OpenLP shows an exception and then aborts:

```
File ".../openlp/plugins/bibles/lib/mediaitem.py", line 1090, in search
    verse_text = ' '.join([verse.text for verse in search_results])
AttributeError: 'NoneType' object has no attribute 'text'
Aborted
```

**Cause (as far as we can tell):** `search()` in `openlp/core/api/versions/v2/plugins.py` runs the media item's
`search` slot with `DirectConnection`, i.e. in the web server's worker thread. Several worker threads then use
the same bible database session at once; the query returns `None` entries, and the exception raised in a PyQt5
slot ends the program (PyQt5 calls `qFatal` for unhandled exceptions in slots).

**Suggested fix:** run plugin searches in the GUI thread (`BlockingQueuedConnection`) or serialise them with a lock.

**Related:** `POST /api/v2/plugins/bibles/search-options` (choose the primary bible) calls
`populate_bible_combo_boxes` in the web server thread. PyQt5 then warns
`QObject::connect: Cannot queue arguments of type 'QList<QPersistentModelIndex>'`.

---

# Dritter Bericht: Online-Bibeln (BibleServer, BibleGateway, Crosswalk)

> Gefunden beim Test in einer Gemeinde (Windows, OpenLP 3.1, Online-Bibel). Mit OpenLP 3.1.8 nachgestellt.
> Betrifft jedes Programm, das über die API sucht, auch OpenLPs eigene Web-Fernbedienung.

**Title:** API v2: bible search with a web bible crashes OpenLP 3.1.x (`sqlite3.ProgrammingError`, thread)

**Steps to reproduce**

1. Select a web bible (downloaded from BibleServer, BibleGateway or Crosswalk) as primary bible.
2. Send a few `GET /api/v2/plugins/bibles/search?text=John%201` requests one after another (no parallel requests).

**Result:** the first request may work; a following one, served by another web server thread, crashes OpenLP:

```
File "openlp/plugins/bibles/lib/importers/http.py", line 768, in get_verse_count
    return BiblesResourcesDB.get_verse_count(book_id, chapter)
File "openlp/plugins/bibles/lib/db.py", line 482, in run_sql
    cursor.execute(query, parameters)
sqlite3.ProgrammingError: SQLite objects created in a thread can only be used in that same thread.
Aborted
```

**Cause:** `BiblesResourcesDB` keeps one module-wide `sqlite3` cursor (`get_cursor()`), created by whichever thread uses
it first. The API runs searches in the web server's worker threads, so the connection is used from several threads.
If an API request is the first user, OpenLP's own GUI search then fails the same way.

**Suggested fix:** `sqlite3.connect(..., check_same_thread=False)` with a lock, one connection per thread, or run API
searches in the GUI thread (`BlockingQueuedConnection`).
