.PHONY: harmonise summary test clean

PYTHON ?= python
HARMONISED_WIDE := outputs/finscope_harmonised.csv
HARMONISED_LONG := outputs/finscope_harmonised_long.csv
PUBLIC_DATA := docs/public_data/finscope_harmonised.csv
PUBLIC_LONG_DATA := docs/public_data/finscope_harmonised_long.csv

harmonise:
	$(PYTHON) scripts/harmonise.py --output $(HARMONISED_WIDE) --long-output $(HARMONISED_LONG)
	cp $(HARMONISED_WIDE) $(PUBLIC_DATA)
	cp $(HARMONISED_LONG) $(PUBLIC_LONG_DATA)
	$(PYTHON) scripts/build_homepage_summary.py --input $(HARMONISED_WIDE) --mapping-file mappings/harmonised_questions.csv --output docs/assets/data/harmonised-summary.json

summary:
	$(PYTHON) scripts/summary_table.py --input $(HARMONISED_WIDE)

test:
	$(PYTHON) -m unittest discover -s tests -v

clean:
	rm -f $(HARMONISED_WIDE) $(HARMONISED_LONG)
