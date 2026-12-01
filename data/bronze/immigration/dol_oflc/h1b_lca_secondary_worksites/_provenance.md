# h1b_lca_secondary_worksites — Source Provenance

This directory holds one bronze data file of its own; every DOL file this topic
reads is in `../h1b_lca_positions/` (see that directory's `_provenance.md`).

## Sources

| File(s) | Source | URL |
|---------|--------|-----|
| census_geocoder_worksites.csv | U.S. Census Bureau Geocoder, batch address geocoding (Public_AR_Current / Census2020_Current) of the Georgia secondary-worksite addresses not already in `../h1b_lca_positions/census_geocoder_worksites.csv`; written by `src/etl/immigration/dol_oflc/geocode_worksites.py` | https://geocoding.geo.census.gov/geocoder/geographies/addressbatch |

- **Retrieved**: 2026-09-26 (5,743 addresses, three batch requests). Only the street,
  city, state (`GA`) and 5-digit ZIP were sent; the request id is a hash of the
  address.
- **SHA-256**: 27e7d346c0b356a7b859559728934bf97973abdcdce51173e8de505af3ec6b67
- **Citation**: U.S. Census Bureau, Census Geocoder (batch geographies service),
  benchmark Public_AR_Current, vintage Census2020_Current.
