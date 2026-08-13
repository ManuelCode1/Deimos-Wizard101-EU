## Nota sul fork

Questo è un fork modificato di [Deimos-Wizard101](https://github.com/Deimos-Wizard101/Deimos-Wizard101)
di Slackaduts e collaboratori, distribuito sotto licenza GPLv3. Progetto originale:
[Discord](https://discord.gg/59UrPJwYDm) | [Wiki](https://github.com/Deimos-Wizard101/Deimos-Wizard101/wiki)

**Cosa cambia in questo fork** (modificato il 12-13/08/2026): dopo una patch
del client di KingsIsle che ha rotto diversi offset/pattern di memoria
hardcoded (non specifico di una singola localizzazione — verificato che
anche l'upstream ha gli stessi pattern rotti), questo fork li ha
ri-derivati e corretti: allocazione dei trampolini per gli hook, gli hook
di movimento/teletrasporto e di root_window, la lettura del testo di
quest/dialoghi, e una riscrittura completa della lettura carte e del
calcolo pip per l'auto combat (che upstream era completamente non
funzionante contro questa revisione del client — rilevava il
combattimento ma non giocava mai nessuna carta). Corretti anche due bug
che potevano bloccare silenziosamente l'intero auto quest o l'intera
applicazione per errori normali/recuperabili. Resoconto tecnico completo
con gli offset esatti in `SESSION_NOTES_2026-08-12.md`.

Come richiesto dalla licenza GPLv3 con cui è distribuito: questa è una
versione modificata del programma originale, e resta sotto licenza
GPLv3 — vedi `LICENSE`.

---

# Guida rapida (metodo testato e funzionante)

## Come avviare

**Non usare `Deimos.exe`** — è una build compilata non aggiornata e può
dare errori. Il metodo corretto e testato è avviare direttamente dai
sorgenti Python:

1. Assicurati di aver fatto il login su Wizard101 con il personaggio che
   vuoi usare (il client di gioco deve essere già aperto).
2. Fai doppio click su **`start.bat`** — apre Deimos direttamente dai
   sorgenti (`.venv\Scripts\python.exe Deimos.py`), senza bisogno dell'exe
   compilato.

Se `start.bat` non c'è o vuoi lanciarlo manualmente da terminale:
```
.venv\Scripts\python.exe Deimos.py
```

## Come agganciare il client (Hook)

1. Nella GUI di Deimos, vai nella tab **Launcher**.
2. Clicca **Hook** sul client che vuoi controllare. Dovresti vedere un
   messaggio tipo "Manually hooked client 'p1'".
3. Se l'aggancio fallisce con un errore tipo *"Pattern ... failed. You
   most likely need to restart the client"*, il problema NON è del
   codice: è quasi sempre un hook rimasto "sporco" da una sessione
   precedente chiusa in modo non pulito. **Soluzione**: chiudi
   completamente Wizard101 (non solo Deimos) e riapri il gioco, poi
   riprova ad agganciare.

## Hotkey principali

- `F3` — Auto quest (attiva/disattiva)
- `F4` — Auto dialogo (**serve insieme a F3** per far avanzare i dialoghi
  con gli NPC — F3 da solo aspetta passivamente che il dialogo finisca)
- `F9`/tasto configurato — Auto combat (attiva/disattiva)
- `F2` — Auto sigillo
- `X` — Premi X su tutti i client
- `F1` — Freecam

L'elenco completo degli hotkey è in `Deimos-config.ini`. Qualunque
modifica al config richiede un riavvio del tool.

## Configurare l'auto combat (Playstyle)

L'auto combat usa una configurazione testuale personalizzabile, non
funziona "a caso" di default:

1. Vai nella tab **Combat** della GUI.
2. Clicca l'icona **import** e seleziona un file di configurazione
   (formato testo — vedi `SESSION_NOTES_2026-08-12.md` per esempi pronti
   e testati, inclusa una config completa per un mazzo Armonia).
3. Clicca l'icona **refresh/applica** per attivarla.
4. **Importante**: la config NON persiste tra un riavvio e l'altro di
   Deimos — va reimportata ogni volta che riavvii il tool.

Sintassi rapida: `any<damage> @ enemy | any<blade> @ self | pass` — prova
le opzioni da sinistra a destra, la prima che riesce a giocare vince il
turno. Si possono aggiungere condizioni (`?(self.health < 30%) ...`),
bersagli (`@ boss`, `@ aoe`, `@ enemy`), e incantamenti nello stesso
turno (`carta[any<enchant>] @ bersaglio`). Documentazione completa in
`libs/wizsprinter/wizwalker/extensions/wizsprinter/combat_backends/CONDITIONS.md`.

## Se qualcosa smette di funzionare durante una sessione

- **Un hook fallisce o il client si comporta stranamente**: riavvia
  Wizard101 (il gioco, non solo Deimos) — quasi sempre risolve.
- **L'auto quest si ferma da solo senza motivo apparente**: controlla i
  log della finestra di Deimos, potrebbe essere un errore non gestito in
  una zona particolare (es. istanze abitazione) — segnalalo se succede,
  molti casi noti sono già stati corretti in questo fork.
- **Chiudere Deimos**: usa sempre la X della finestra, non terminare il
  processo a forza (task manager, kill del terminale) — un chiusura non
  pulita può lasciare un hook "orfano" nel gioco che poi impedisce il
  prossimo aggancio (vedi sopra).

## Importante
- Questo è uno strumento gratuito, resterà tale.
- L'auto quest e l'auto sigillo sono codice generalizzato per natura:
  non è possibile coprire ogni singolo caso/quest particolare.
- Ci sono funzionalità più avanzate nella GUI (bot creator, flythrough
  creator) documentate nel [wiki originale](https://github.com/Deimos-Wizard101/Deimos-Wizard101/wiki).
