# Smart Order Routing for Downstream Energy

**Gandolfi Insight Working Paper · Version 1.0**  
Philipp Gandolfi · Basel · ORCID 0009-0001-6326-384X

[Deutsche Leitfassung](docs/SOR_Energy_Downstream_DE_v1.0.pdf) · [English companion](docs/SOR_Energy_Downstream_EN_v1.0.pdf)

The working paper specifies how to qualify a supply option, release a quote, reserve physical capacity, and resolve a supplier refusal after customer acceptance. Both PDFs use the same eight-page structure.

**Evidence level.** The package contains SAMPLE DATA. The customer-price responses, storage, and nomination acknowledgements are model inputs or local simulations. There is no production ERP, CTRM, terminal, or compliance integration. The sample is a single lane with fixed lot sizes and one currency. Candidate files and approved policies are assumed to come from a validated upstream source. Real identity, authorisation, disclosure, external messages, and system-of-record updates remain implementation work.

## Reproduce the sample

Python 3.10 or newer with SQLite from the standard library.

```sh
python3 -m unittest discover -s tests -v
python3 -m reference.sample > reproduced_trace.json
cmp reproduced_trace.json examples/sample_trace.json
```

The trace shows A selected at 1,680 CU, quote release, customer acceptance, supplier refusal, and a new nomination on distinct capacity. Tests cover incomplete requests, a wrong terminal, expired cut-offs, the customer price gate, concurrent claims on a lot, a failed batch, an open earlier nomination, changes to the customer promise, and an append-only journal.

## Rebuild the PDFs

Install Pandoc and the DejaVu font family. Use a Python environment with the dependencies listed below.

```sh
python3 -m pip install -r docs/requirements.txt
python3 docs/build.py
```

The source files are [DE.md](docs/DE.md) and [EN.md](docs/EN.md). Both use [build.py](docs/build.py). Use `--fonts /path/to/dejavu` if your font directory differs. This package also contains the built PDFs, so readers do not need the build dependencies.

## Release files

[Release v1.0.0](https://github.com/philipp-gandolfi/sor-energy-downstream/releases/tag/v1.0.0) contains both working papers and the downloadable reference kit. The verification workflow runs the tests, reproduces the sample trace, and checks the file hashes on pushes and pull requests.

## Attribution and licence

Gandolfi, P. (2026). *Smart Order Routing for Downstream Energy: From a supply option to an executable nomination*. Gandolfi Insight Working Paper, Version 1.0. The German edition is the lead edition. Version 1.0 is the first release of this package and incorporates revisions to earlier circulation drafts. No DOI is assigned by this package.

- Paper text and figures: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Code: [Apache-2.0](LICENSE).
