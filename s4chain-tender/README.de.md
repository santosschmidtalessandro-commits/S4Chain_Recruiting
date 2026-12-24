# S4Chain Tender Dashboard: Anleitung

Diese Anleitung ist für alle, die das Dashboard starten oder benutzen möchten. Programmierkenntnisse sind nicht nötig.
Englische Kurzfassung für Entwickler: [README.md](README.md)

**Wohin möchtest du?**

- [Was ist das Projekt?](#was-ist-das-projekt)
- [Täglich starten und beenden](#täglich-starten-und-beenden) (alles ist schon eingerichtet)
- [Erste Einrichtung](#erste-einrichtung) (neuer Rechner)
- [Das Dashboard benutzen](#das-dashboard-benutzen)
- [Passwort vergessen, Benutzer anlegen](#benutzer-und-passwörter)
- [Hilfe bei Fehlern](#hilfe-bei-fehlern)
- [Für Entwickler](#für-entwickler)

## Was ist das Projekt?

Behörden, Kliniken und andere öffentliche Auftraggeber müssen viele SAP-Aufträge öffentlich ausschreiben. Das Projekt
sammelt solche Ausschreibungen und hilft dem Team bei der Frage: **Lohnt es sich, ein Angebot abzugeben?**

Mit dem Dashboard kannst du:

- Ausschreibungen ansehen, durchsuchen und filtern
- sie mit Punkten bewerten und eine Empfehlung bekommen
- festhalten, wer zuständig ist und was als Nächstes zu tun ist
- den Stand verfolgen, von „Neu“ bis „Gewonnen“ oder „Abgelehnt“

Die Ausschreibungen stammen aus [TED](https://ted.europa.eu), dem Portal der EU für öffentliche Aufträge. Am Anfang
sind 20 gespeicherte Beispiele vom 16. Dezember 2026 enthalten.

### Die zwei Teile

| Teil | Aufgabe | Ordner |
|---|---|---|
| **Backend** | Arbeitet unsichtbar im Hintergrund: speichert die Daten, prüft die Anmeldung, berechnet die Punkte | `backend` |
| **Frontend** | Die Webseite, die du im Browser siehst und bedienst (das Dashboard) | `s4chain-tender` |

**Beide Teile müssen gleichzeitig laufen.** Deshalb brauchst du immer zwei Terminals. Ein Terminal ist ein Fenster, in
das man Befehle eintippt.

Das Projekt ist ein Prototyp und läuft nur auf deinem eigenen Rechner. Andere können deine Seite nicht öffnen und sehen
deine Eingaben nicht.

## Täglich starten und beenden

Voraussetzung: Die [erste Einrichtung](#erste-einrichtung) ist erledigt.

### Schritt 1: Projekt öffnen

1. Öffne **VS Code**.
2. Klicke auf **Datei → Ordner öffnen** und wähle den Projektordner. Das ist der Ordner, in dem `backend` und
   `s4chain-tender` liegen.

### Schritt 2: Backend starten

1. Klicke in VS Code oben auf **Terminal → Neues Terminal**.
2. Kopiere diese zwei Zeilen hinein und drücke **Enter**:

   ```powershell
   cd backend
   .venv\Scripts\python run.py
   ```

3. Warte, bis diese Zeilen erscheinen:

   ```
   API:  http://127.0.0.1:8000/docs
   Demo: http://localhost:8501
   Ctrl+C stops both.
   ```

✅ Das Backend läuft. **Lass dieses Terminal offen.**

### Schritt 3: Frontend starten

1. Öffne ein **zweites** Terminal: wieder **Terminal → Neues Terminal**.
2. Kopiere diese zwei Zeilen hinein und drücke **Enter**:

   ```powershell
   cd s4chain-tender
   npm.cmd run dev
   ```

3. Warte, bis eine Zeile mit `http://localhost:5173` erscheint.

✅ Das Frontend läuft. **Lass auch dieses Terminal offen.**

### Schritt 4: Dashboard öffnen

1. Öffne im Browser **http://localhost:5173**
2. Melde dich mit deinem Benutzernamen und Passwort an.

✅ Fertig: Du siehst die Liste der Ausschreibungen.

### Beenden

Klicke nacheinander in beide Terminals und drücke jeweils **Strg+C**. Fragt Windows, ob der Vorgang abgebrochen werden
soll, tippe `J` und drücke **Enter**. Deine Eingaben bleiben gespeichert.

### Welche Adresse ist was?

| Adresse | Was du dort siehst |
|---|---|
| **http://localhost:5173** | **Das Dashboard. Diese Seite brauchst du.** |
| http://localhost:8501 | Testoberfläche des Backends (dunkel, auf Englisch) mit zusätzlichen Funktionen |
| http://127.0.0.1:8000/docs | Technische Beschreibung für Entwickler |

## Erste Einrichtung

Das machst du auf jedem Rechner nur **einmal**. Du brauchst dafür Internet.

### Schritt 1: Programme installieren

| Programm | Wofür | Download |
|---|---|---|
| VS Code | Projekt öffnen, Terminals benutzen | [code.visualstudio.com](https://code.visualstudio.com) |
| Git | Projekt herunterladen und aktualisieren | [git-scm.com](https://git-scm.com/downloads) |
| Python 3.11 oder neuer | Für das Backend | [python.org](https://www.python.org/downloads/) |
| Node.js 22 oder neuer | Für das Frontend | [nodejs.org](https://nodejs.org/en/download) |

Setze bei der Installation von Python das Häkchen **„Add python.exe to PATH“**.

<details>
<summary><strong>Keine Administratorrechte? So bekommst du Node.js trotzdem</strong></summary>

Frag vorher kurz eure IT, falls es Regeln für zusätzliche Programme gibt.

1. Lade auf [nodejs.org](https://nodejs.org/en/download) die Windows-Version als **.zip** herunter, nicht als `.msi`.
2. Klicke mit der rechten Maustaste auf die Datei und wähle **Alle extrahieren**. Entpacke sie an einen festen Ort,
   zum Beispiel in einen neuen Ordner `Programme` in deinem Benutzerordner.
3. Öffne den entpackten Ordner, in dem die Datei `node.exe` liegt. Klicke oben in die Adressleiste und kopiere den Pfad.
4. Öffne das Startmenü, tippe **Umgebungsvariablen** und wähle **Umgebungsvariablen für dieses Konto bearbeiten**.
5. Klicke im oberen Bereich auf **Path**, dann auf **Bearbeiten → Neu** und füge den Pfad ein.
6. Bestätige alle Fenster mit **OK**.

</details>

**Prüfen:** Starte VS Code neu, öffne ein Terminal (**Terminal → Neues Terminal**) und gib ein:

```powershell
git --version
python --version
node --version
```

✅ Nach jedem Befehl erscheint eine Versionsnummer. Falls nicht: [Hilfe bei Fehlern](#hilfe-bei-fehlern).

### Schritt 2: Projekt herunterladen

Wenn der Projektordner schon auf deinem Rechner liegt, überspringe diesen Schritt.

```powershell
cd $HOME
git clone --branch platform https://github.com/santosschmidtalessandro-commits/S4Chain_Recruiting.git
```

Öffne danach in VS Code über **Datei → Ordner öffnen** den neuen Ordner `S4Chain_Recruiting`. Er liegt in deinem
Benutzerordner.

### Schritt 3: Backend einrichten

Öffne ein neues Terminal und gib ein:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python run.py
```

Das kann einige Minuten dauern. Danach legst du deinen Benutzer an:

1. **`User name`:** Tippe einen Benutzernamen ein, **klein geschrieben und ohne Leerzeichen**, zum Beispiel
   `vorname.nachname`. Drücke **Enter**.
2. **`Password`:** Tippe ein Passwort mit **mindestens 12 Zeichen** ein und drücke **Enter**.
   **Beim Tippen siehst du nichts, auch keine Sternchen. Das ist normal.**
3. **`Repeat password`:** Tippe dasselbe Passwort noch einmal ein und drücke **Enter**.

✅ Es erscheint `User ... created with role admin.` Merke dir Benutzernamen und Passwort, am besten in einem
Passwortmanager. **Lass das Terminal offen.**

### Schritt 4: Frontend einrichten

Öffne ein **zweites** Terminal und gib ein:

```powershell
cd s4chain-tender
npm.cmd install
npm.cmd run dev
```

✅ Es erscheint eine Zeile mit `http://localhost:5173`. Öffne diese Adresse im Browser und melde dich an.

Ab jetzt reicht [Täglich starten und beenden](#täglich-starten-und-beenden).

## Das Dashboard benutzen

### Die Seiten (links)

| Seite | Inhalt |
|---|---|
| Dashboard, Ausschreibungen | Alle Ausschreibungen, die mit der nächsten Frist zuerst |
| Favoriten | Ausschreibungen, die du als Favorit markiert hast |
| Entscheidungen | Angebot abgegeben, in Verhandlung, gewonnen, verloren oder abgelehnt |

Über der Liste kannst du nach Titel oder Auftraggeber **suchen** und nach SAP-Modul oder Punkten **filtern**. Fehlt eine
Ausschreibung, klicke auf **Filter zurücksetzen**.

### Eine Ausschreibung bewerten

1. Klicke in der Zeile rechts auf **Details**. Darunter klappt ein Bereich auf.
2. Lies die Beschreibung. **Originalbekanntmachung** öffnet den vollständigen Text bei TED.
3. Wähle unter **Bewertung** für jedes Kriterium 0 (sehr schlecht) bis 5 (sehr gut):

   | Kriterium | Frage dahinter | Gewicht |
   |---|---|---|
   | Fachliche Eignung | Passt die Aufgabe zu uns? (oft schon vorausgefüllt) | 30 % |
   | Referenzen | Können wir passende Projekte nachweisen? | 25 % |
   | Ressourcen | Haben wir genug Leute und Zeit? | 20 % |
   | Wirtschaftlichkeit | Lohnt es sich finanziell? | 15 % |
   | Strategischer Wert | Bringt es uns langfristig weiter? | 10 % |

Jede Auswahl wird **sofort gespeichert**. Punkte und Empfehlung ändern sich direkt.

**Was bedeutet „30–100“ bei den Punkten?** Es fehlen noch Bewertungen. 30 Punkte sind schon sicher, 100 noch möglich.
Sind alle fünf Kriterien bewertet, steht dort eine einzelne Zahl.

| Empfehlung | Bedeutung |
|---|---|
| Angebot erwägen | Mindestens 75 Punkte sind sicher |
| Eskalieren | 60 bis unter 75 Punkte: Die Leitung soll entscheiden |
| Bewertung offen | Es fehlen noch Bewertungen |
| Kein Angebot | 60 Punkte sind nicht erreichbar, oder es gibt einen Ausschlussgrund, zum Beispiel eine abgelaufene Frist |

Die Empfehlung ist nur eine Hilfe. Prüft vor einer Entscheidung immer die Originalbekanntmachung.

### Zuständige Person eintragen

1. Klicke auf **Details** und gehe zum Abschnitt **Zuständigkeit**.
2. Trage bei **Zuständig** einen Namen ein und, wenn du möchtest, den **nächsten Schritt**.
3. Klicke auf **Speichern**. **Hier wird nicht automatisch gespeichert.**

Die Person braucht kein Benutzerkonto. Sie wird aber **nicht benachrichtigt**, sag ihr also selbst Bescheid.

### SAP-Module, Favorit und Status

- **SAP-Module:** Häkchen setzen. Am Anfang ist nichts gesetzt, deshalb findet der Modulfilter zuerst nichts.
- **Favorit:** Klicke auf **Als Favorit speichern**. Die Ausschreibung steht dann auf der Seite Favoriten.
- **Status:** Es erscheinen nur die Schritte, die gerade möglich sind.

Der übliche Weg: **Neu → Interessant → Angebotsentscheidung → Angebot abgegeben → Verhandlung → Gewonnen** oder
**Verloren**. Vor der Abgabe kannst du jederzeit **Ablehnen** wählen. Versehentlich abgelehnt? Mit **Status: Neu** holst
du die Ausschreibung zurück.

### Neue Ausschreibungen aus TED holen

Das geht bisher nur in der Testoberfläche des Backends:

1. Öffne **http://localhost:8501** und melde dich mit demselben Benutzer an.
2. Klicke links auf **Tenders** und öffne **Fetch new notices from TED**.
3. Wähle, wie viele Tage zurück gesucht werden soll, und klicke auf **Fetch from TED**.

Die neuen Ausschreibungen erscheinen danach auch im Dashboard. Deine Bewertungen bleiben erhalten.

### Wann sehe ich Änderungen von anderen Fenstern?

Die Liste aktualisiert sich alle 30 Sekunden von selbst. Mit **F5** geht es sofort. Wurde dieselbe Ausschreibung
inzwischen an anderer Stelle geändert, bekommst du einen Hinweis, statt die Änderung unbemerkt zu überschreiben.

## Benutzer und Passwörter

- Jeder Rechner hat eigene Benutzer. Ein Benutzer von einem anderen Rechner funktioniert bei dir nicht.
- Nach 8 Stunden oder wenn du den Browser-Tab schließt, musst du dich neu anmelden.
- **Schreibe Passwörter nie in diese Datei oder in andere Projektdateien.** Alles, was auf GitHub landet, bleibt dort
  im Verlauf sichtbar.

Öffne für die folgenden Befehle ein neues Terminal im Projektordner. Ersetze `vorname.nachname` durch den Benutzernamen.

**Passwort vergessen:**

```powershell
cd backend
.venv\Scripts\python -m app.cli set-password vorname.nachname
```

**Weiteren Benutzer anlegen:**

```powershell
cd backend
.venv\Scripts\python -m app.cli create-user vorname.nachname
```

## Neueste Version holen

1. Beende Backend und Frontend mit **Strg+C**.
2. Öffne ein neues Terminal im Projektordner und gib ein:

   ```powershell
   git switch platform
   git pull
   cd backend
   .venv\Scripts\python -m pip install -r requirements-dev.txt
   cd ..\s4chain-tender
   npm.cmd install
   ```

3. [Starte alles wieder wie gewohnt.](#täglich-starten-und-beenden) Deine Daten bleiben erhalten.

## Hilfe bei Fehlern

| Was du siehst | Was du tust |
|---|---|
| Die Seite http://localhost:5173 lädt nicht | Das Frontend läuft nicht: [Schritt 3](#schritt-3-frontend-starten) |
| `Das Backend antwortet nicht` | Das Backend läuft nicht: [Schritt 2](#schritt-2-backend-starten) |
| `Benutzername oder Passwort ist falsch` | Benutzernamen genau prüfen, beim Passwort auf Groß- und Kleinschreibung achten. Sonst ein [neues Passwort setzen](#benutzer-und-passwörter) |
| `Die Anmeldung ist abgelaufen` | Einfach neu anmelden |
| `cd` meldet, dass der Pfad nicht gefunden wurde | Das Terminal ist im falschen Ordner. Schließe es und öffne über **Terminal → Neues Terminal** ein neues |
| `.venv\Scripts\python` wird nicht gefunden | Du bist nicht im Ordner `backend`, oder die [Einrichtung](#schritt-3-backend-einrichten) fehlt noch |
| `node`, `npm.cmd`, `python` oder `git` wird nicht erkannt | VS Code komplett schließen und neu öffnen. Hilft das nicht, das Programm [installieren](#schritt-1-programme-installieren) |
| `npm` kann nicht geladen werden, weil die Ausführung von Skripts deaktiviert ist | Tippe `npm.cmd` statt `npm` |
| `Found another Vite dev process for this project` | Kein Problem: Das Frontend läuft schon. Öffne http://localhost:5173 |
| `Port 8000 is already in use` oder `Port 8501 is already in use` | Das Backend läuft schon in einem anderen Terminal. Nutze es weiter oder beende es dort mit **Strg+C** |
| Beim Passwort erscheint nichts | Das ist normal. Tippe weiter und drücke **Enter** |
| Texte auf der Seite klingen seltsam | Der Browser übersetzt automatisch. Schalte die Übersetzung für diese Seite aus |

Nichts davon hilft? Kopiere die **vollständige** Meldung aus dem Terminal und schicke sie dem Entwicklerteam.

## Für Entwickler

### Zusammenspiel

- **Verbindung:** Vite leitet `/api` an `http://127.0.0.1:8000` weiter (`vite.config.js`), `APP_CORS_ORIGINS` wird
  nicht benötigt. Das gilt für `npm run dev` und `npm run preview`. Auf einem Server muss der Webserver dieselbe
  Weiterleitung übernehmen.
- **Daten:** Frontend und Backend-Demo nutzen dieselbe Datenbank (`backend\app.db`).
- **Schutz vor Überschreiben:** Jede Änderung sendet die `version` der Bewertung mit. Bei Status 409 wird nichts
  gespeichert und die Liste neu geladen.

### Status in der API

| Anzeige | API |
|---|---|
| Neu | `Identified` |
| Interessant | `Qualified` |
| Angebotsentscheidung | `Bid/no-bid` |
| Angebot abgegeben | `Submitted` |
| Verhandlung | `Negotiation` |
| Gewonnen, Verloren | `Won`, `Lost` |
| Abgelehnt | `No bid` |

### Aufbau

| Pfad | Zweck |
|---|---|
| `src/api.js` | Alle Aufrufe an das Backend, Anmelde-Token |
| `src/labels.js` | Deutsche Texte für API-Werte, Hilfsfunktionen für die Anzeige |
| `src/App.jsx` | Wechselt zwischen Anmeldung und Dashboard |
| `src/Login.jsx` | Anmeldung |
| `src/Dashboard.jsx` | Kennzahlen, Filter, Liste und Aktualisierung |
| `src/TenderDetail.jsx` | Bewertung, SAP-Module, Favorit und Status |
| `src/NextStepForm.jsx` | Zuständige Person und nächster Schritt |
| `dashboard.html` | Ursprünglicher Entwurf mit Beispieldaten, nicht angebunden |

`npm.cmd run lint` prüft den Code, `npm.cmd run build` erstellt die fertigen Dateien in `dist/`.
Mehr zum Backend und zur API: [`../backend/README.md`](../backend/README.md)

### Noch nicht enthalten

- Seiten für Freelancer und Recruiting
- Los, Kontakt, Marge und die übrigen Registerfelder (in der Backend-Demo vorhanden)
- Ausschreibungen im Dashboard von Hand anlegen oder aus TED abrufen (in der Backend-Demo vorhanden)
- Deutsche Texte für die Gründe bei „Kein Angebot“, die API liefert sie auf Englisch
- Automatisierte Frontend-Tests
