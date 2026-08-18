# Boss: Il Direttore (The Headmaster) — Dream Shrine, Empyrea Parte 2

Quest: "Sconfiggi Il Direttore" (zona `Empyrea/Interiors/EM_Z15_DreamShrine`).

Prima di questi fix (2026-08-18) il combattimento restava bloccato 20-40+
minuti senza fare mai danno reale, con la vita del giocatore che scendeva
fino a valori critici (<3%) ripetutamente — il bot indovinava a caso tra
le carte-risposta del quiz, subendo penalità di vita massima ad ogni
tentativo sbagliato invece di rispondere correttamente o astenersi.

## I 4 round-quiz

Ad intervalli (non solo all'inizio: si ripetono periodicamente durante
tutto lo scontro), il mazzo normale viene sostituito da carte speciali.
Bisogna rispondere con la carta giusta o si subisce una penalità:

| Round | Carte in mano | Risposta corretta (personaggio Balance, solo) | Penalità se sbagliata/nessuna |
|---|---|---|---|
| Attendance | `Wand-Shadow-Attendance-1..4` | sempre **1** (= numero di giocatori nello scontro) | -10% HP max |
| Homework | `Wand-{Scuola}-Homework` × 7 scuole | **Balance**, se presente tra le 7 | -20% HP max |
| Lecture | `Lecture - Listen / Ask Questions / Participate / Take Notes / Snack Break` | una qualsiasi tranne **Snack Break** | stordimento |
| Pop Quiz | `Wand-{Scuola}-PopQuiz` × 6 (Balance sempre assente) | **non risolvibile senza OCR** — bisognerebbe leggere l'aura/scuola mostrata a schermo dal boss | -40% HP max |

Regola generale osservata (comunità + verifica live): se la propria scuola
compare tra le opzioni, la risposta è la propria scuola; se manca, la
risposta è la scuola opposta. Per Balance questo si rompe al round Pop
Quiz: **Balance non ha un'opposta definita** nella ruota di Wizard101
(Fire↔Ice, Life↔Death, Storm↔Myth — Balance sta a sé). Per questo il Pop
Quiz resta volutamente irrisolto: rispondere a caso avrebbe la stessa
probabilità di successo di non rispondere affatto, ma con downside
peggiore se si sbaglia la carta scelta (nessuna delle 6 è "sicura" come
invece lo sono 4 delle 5 opzioni Lecture).

## Implementazione

- `libs/wizsprinter/wizwalker/extensions/wizsprinter/sprinty_combat.py`,
  `does_card_contain_reqs()`: le carte `Wand-Shadow-Attendance*`,
  `*-Homework`, `*-PopQuiz` e `Lecture - Snack Break` sono escluse dal
  matching generico (`any<damage>` ecc.) — altrimenti il motore le
  considera candidate valide per QUALSIASI priorità generica basata su
  `type_damage`/`type_aoe`, scegliendo a caso tra le risposte invece di
  rispondere quella giusta (o di astenersi quando non c'è una risposta
  giusta nota).
- `combat_config.txt` (riga unica, in cima, prima di tutto il resto):
  `"Wand-Shadow-Attendance-1" @ boss | "Wand-Balance-Homework" @ boss | ...`
  — priorità letterali per le uniche due risposte deterministiche. Non
  c'è una priorità per Lecture (4 risposte su 5 sono già sicure, lasciate
  al matching generico) né per Pop Quiz (nessuna risposta sicura nota).

Se in futuro emerge un modo per leggere via memoria quale scuola/aura
mostra il boss nel round Pop Quiz (es. tramite `CombatResolver.global_effect()`/
`battlefield_effects()`, verificato non popolato per questo boss al
momento di questa nota), quel round diventerebbe risolvibile allo stesso
modo degli altri tre.

Sconfitto per la prima volta il 2026-08-18 dopo questi fix.
