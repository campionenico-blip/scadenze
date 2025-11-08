# Scadenze – Gestore di prodotti in scadenza

Applicazione da riga di comando per tenere traccia dei prodotti nel frigo o
nella dispensa, registrare le date di scadenza e ricevere suggerimenti di
ricette per gli alimenti che stanno per scadere.

## Requisiti

- Python 3.9 o superiore.

Non sono necessarie librerie esterne: lo script utilizza soltanto la libreria
standard di Python.

## Installazione

Clona il repository e assicurati di trovarti nella cartella del progetto::

```bash
git clone <repo>
cd scadenze
```

## Utilizzo

Lo script principale è `scadenze.py`. Avvia il programma tramite `python` e
scegli uno dei comandi disponibili.

### Aggiungere un prodotto

```bash
python scadenze.py add --barcode 8000500310427 --expires 2024-05-01
```

Se il codice a barre è presente nel catalogo integrato, il nome del prodotto
verrà compilato automaticamente. In caso contrario il programma richiederà di
inserirlo manualmente. È anche possibile specificare direttamente il nome:

```bash
python scadenze.py add --name "Yogurt greco" --expires 2024-04-26
```

### Visualizzare l'inventario

```bash
python scadenze.py list
```

Mostra tutti i prodotti salvati, ordinati per data di scadenza.

### Ottenere suggerimenti di ricette

```bash
python scadenze.py recipes --days 5
```

Propone ricette utilizzando gli ingredienti che scadono entro il numero di
giorni indicato (di default 3).

## Dati salvati

L'inventario viene memorizzato nel file `inventory.json` nella cartella del
progetto. Puoi modificarlo o cancellarlo manualmente se desideri ripartire da
zero.

## Estensioni possibili

- Ampliare il catalogo di codici a barre.
- Integrare servizi esterni per il recupero di ricette.
- Creare un'interfaccia grafica o web.

