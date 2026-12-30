# Judeo-Urdu | One play, two spellings

The [British Library][bl] lists Amānat's play *Indar Sabha* as **אנדר צבא**.
[Aaron D. Rubin][rubin1] prints **אינדר סבהא**. Removing vowel points cannot
reconcile these two titles. The letters themselves differ. A search for
either spelling should find the play and show the reader both sources.

## Try a lookup

From the repository root, run these commands with Python 3.11 or later.
The lookup uses the standard library and works offline.

```sh
python -X utf8 -m urdu.judeo_urdu.lookup "אנדר צבא"
python -X utf8 -m urdu.judeo_urdu.lookup "اندر سبھا"
python -X utf8 -m urdu.judeo_urdu.lookup "इंदर सभा"
python -X utf8 -m urdu.judeo_urdu.lookup "Indar Sabha"
```

All four searches return the record `indar-sabha`. Its `forms` array
keeps each Hebrew spelling paired with its citation. Omit the query to
list the entire [manifest](manifest.json). Results are UTF-8 JSON.

| Record | Hebrew spelling in the cited source | Reading | Source |
|---|---|---|---|
| Play title | אנדר צבא | Indar Sabha | [British Library, Or 13287][bl] |
| Same play | אינדר סבהא | Indar Sabhā | [Rubin, p. 1][rubin1] |
| Play title | לילי מגנו | Laila Majnu | [Rubin, p. 1][rubin1] |
| Title | בול | Bol | [Rubin, p. 2][rubin2] |
| Phrase from *Bol* | סַמְבּוּסַךּ גַּרַם הֵי | sambūsak garam he | [Rubin, p. 2, note 3, citing *Bol*, p. 12][rubin2] |

## What happens when the points are missing?

Search for the word meaning “hot” in the last row.

```sh
python -X utf8 -m urdu.judeo_urdu.lookup "גַּרַם"
python -X utf8 -m urdu.judeo_urdu.lookup "גרם"
python -X utf8 -m urdu.judeo_urdu.lookup --unpointed "גרם"
```

The first query finds the phrase. The second gives no match. The third
finds it again and returns the original pointed text. The flag ignores
Hebrew combining marks, including dagesh, on both sides of the comparison.
This can collapse distinct readings. Every matching record is returned.

Search compares contiguous whole words, folds case and whitespace, and
treats canonically equivalent Unicode sequences alike. The `search_aliases`
are editorial aids in modern Urdu, Hindi and Latin script. For instance,
`समोसा गरम है` is a modern rendering of the phrase. Only the Hebrew
`forms` represent spellings transcribed from the cited sources. The tool
does not generate transliterations or resolve unknown spellings.

## Scope

The lab uses `judeo_urdu` as a local dialect identifier for this historical
written variety. The tag `ur-Hebr` describes Urdu in Hebrew script.
[Rubin's study][book] describes a small textual corpus. [Gamliel's
review][review] discusses the limits of the evidence for treating it as
a distinct variety. These four records establish no particular accent,
speaker identity or present-day speech community. They add zero clips to
the speech experiments.

To add a spelling, link it to a source and a specific page or catalogue
field. Group spellings only when the sources support the identification.
Run the [tests](test_lookup.py) from the repository root.

```sh
python -X utf8 -m unittest urdu.judeo_urdu.test_lookup
```

[bl]: https://searcharchives.bl.uk/catalog/032-003380138
[book]: https://www.gorgiaspress.com/a-unique-hebrew-glossary-from-india-an-analysis-of-judeo-urdu
[rubin1]: https://api.pageplace.de/preview/DT0400.9781463237349_A38591309/preview-9781463237349_A38591309.pdf#page=13
[rubin2]: https://api.pageplace.de/preview/DT0400.9781463237349_A38591309/preview-9781463237349_A38591309.pdf#page=14
[review]: https://eprints.gla.ac.uk/190034/7/190034.pdf#page=2
