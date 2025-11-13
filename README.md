````markdown
# fimtyper_parser

Python script to parse **fimtyper** result folders and generate a consolidated Excel summary.

Each sample has its own subfolder with a `results_tab.txt` file, for example:

- `...\fimtyper\file1\results_tab.txt`
- `...\fimtyper\file2\results_tab.txt`

The script walks through all subfolders, extracts FimH typing results, and produces a single Excel summary.

---

## Requirements

Install dependencies:

```bash
pip install pandas openpyxl
````

---

## How to Run

From the folder where the script lives:

```bash
python fimtyper_parser.py
```

The script will prompt you:

```
Enter path to fimtyper folder (or leave blank to exit):
```

Paste the folder that contains all the fimtyper results, for example:

```
X:\path\to\fimtyper
```

---

## What the Script Does

For each subfolder:

* If the file contains a FimH result table, it extracts:

  * Fimtype
  * Identity
  * Query/HSP
  * Contig
  * Position in contig
  * Accession no.

* If the file contains:

  ```
  No FimH type found.
  ```

  It records:

  * `Fimtype = "No FimH type found."`
  * other fields empty

---

## Output

The script writes an Excel file to the same directory you provided:

```
fimtyper_summary_YYYYMMDD_HHMMSS.xlsx
```

Columns included:

* `id` (folder name)
* `Fimtype`
* `Identity`
* `Query/HSP`
* `Contig`
* `Position in contig`
* `Accession no.`

---

## Notes

* The script prints verbose progress so you can see which folders were processed.
* It also reports folders that had no results or missing files.

````


