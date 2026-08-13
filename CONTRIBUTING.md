🇮🇹 [Italiano](#italiano) | 🇬🇧 [English](#english)

# Italiano

## Contribuire

Pull request benvenute — soprattutto per correggere pattern/offset rotti
da una nuova patch KingsIsle, dato che è il tipo di rottura più comune e
ricorrente per questo progetto.

## Metodologia per correggere un offset/pattern rotto

Quando KingsIsle rilascia una patch, il compilatore può cambiare
struct/funzioni in modi non prevedibili staticamente. Il metodo che ha
funzionato per tutti i fix di `SESSION_NOTES_2026-08-12.md`:

1. **Parti da `tools/diagnostics/diagnose.py`** per capire rapidamente
   cosa è rotto (quale hook fallisce, quale lettura torna vuota/sbagliata).

2. **Per un pattern (hook) che non matcha più**: prova prima una ricerca
   fuzzy (tolleranza di qualche byte diverso). Se anche quella fallisce
   con zero risultati, la funzione è stata probabilmente ristrutturata,
   non solo ricompilata — serve trovarla dal comportamento reale, non
   dalla somiglianza di byte. `tools/diagnostics/_hw_watchpoint.py`
   implementa un vero debugger Windows (registri hardware Dr0-Dr7) per
   osservare QUALE istruzione tocca davvero un indirizzo mentre succede
   qualcosa in gioco (es. cammini e guardi quale istruzione scrive la tua
   posizione). Validalo sempre prima con il suo self-test
   (`if __name__ == "__main__"`, usa un notepad.exe usa-e-getta) prima di
   puntarlo al gioco vero.

3. **Per un offset di struct che non fa più quello che dovrebbe** (es.
   legge sempre 0, o punta a un indirizzo palesemente sbagliato tipo
   dentro al codice del modulo invece che nello heap): scandaglia un
   range di offset vicini cercando un puntatore "verosimile" (nel range
   heap, il cui primo qword sembra una vtable — cioè punta anch'esso nel
   modulo), poi VERIFICA seguendo la catena fino a un valore leggibile e
   sensato (es. un nome di incantesimo reale, un ID che combacia con
   quello del client). Non fidarti mai di un candidato senza questa
   verifica finale — offset "plausibili" ma sbagliati sono comuni.

4. **Conferma sempre dal vivo**, con il gioco vero in esecuzione, non solo
   in isolamento. Se possibile fai confermare all'utente cosa vede a
   schermo (es. quale testo/carta/nome) per incrociare col dato letto.

5. **Nota importante**: gli shift di offset in questo codebase NON sono
   uniformi — offset diversi nella stessa classe/struct si sono spostati
   di quantità diverse dopo la stessa patch (vedi Fix 6/7/8 in
   `SESSION_NOTES_2026-08-12.md`: -128, -144, -208 byte rispettivamente).
   Non assumere che "trovato uno spostamento pulito" significa che si
   applica anche agli altri campi vicini.

## Cosa includere in una PR

- Riferimento alla revisione del client testata (`Bin\revision.dat`).
- Un commento nel codice che spiega COSA era rotto e COME hai verificato
  il nuovo valore (non solo il nuovo numero).
- Se possibile, conferma che il fix funziona dal vivo, non solo che il
  codice "sembra giusto".

---

# English

## Contributing

Pull requests welcome — especially for fixing patterns/offsets broken by
a new KingsIsle patch, since that's the most common and recurring type
of breakage for this project.

## Methodology for fixing a broken offset/pattern

When KingsIsle ships a patch, the compiler can change structs/functions
in ways that aren't statically predictable. This is the method that
worked for every fix in `SESSION_NOTES_2026-08-12.md`:

1. **Start with `tools/diagnostics/diagnose.py`** to quickly see what's
   broken (which hook fails, which read comes back empty/wrong).

2. **For a pattern (hook) that no longer matches**: try a fuzzy search
   first (tolerate a handful of differing bytes). If that also comes up
   with zero matches, the function was likely restructured, not just
   recompiled - you need to find it from real behavior, not byte
   similarity. `tools/diagnostics/_hw_watchpoint.py` implements a real
   Windows debugger (hardware Dr0-Dr7 registers) to observe WHICH
   instruction actually touches an address while something happens in
   game (e.g. walk around and see which instruction writes your
   position). Always validate it with its own self-test first
   (`if __name__ == "__main__"`, uses a disposable notepad.exe) before
   pointing it at the real game.

3. **For a struct offset that no longer does what it should** (e.g.
   always reads 0, or points somewhere obviously wrong like inside the
   module's own code instead of the heap): scan a range of nearby
   offsets for a "plausible" pointer (heap range, whose first qword
   looks like a vtable pointer - i.e. also points into the module), then
   VERIFY by following the chain to a readable, sensible value (a real
   spell name, an ID that matches the client's own). Never trust a
   candidate without this final verification - plausible-looking but
   wrong offsets are common.

4. **Always confirm live**, against the real running game, not just in
   isolation. If possible, have the user confirm what they see on
   screen (which text/card/name) to cross-check against the value read.

5. **Important note**: offset shifts in this codebase are NOT uniform -
   different offsets in the same class/struct moved by different
   amounts after the same patch (see Fix 6/7/8 in
   `SESSION_NOTES_2026-08-12.md`: -128, -144, -208 bytes respectively).
   Don't assume "found a clean shift" means it applies to other nearby
   fields too.

## What to include in a PR

- Reference to the client revision you tested against (`Bin\revision.dat`).
- A code comment explaining WHAT was broken and HOW you verified the new
  value (not just the new number).
- If possible, confirmation that the fix works live, not just that the
  code "looks right".
