PREFIX ?= /usr/local
ID := io.github.seratg.MangoSettings
LIB := $(DESTDIR)$(PREFIX)/lib/mango-settings
SHARE := $(DESTDIR)$(PREFIX)/share

install:
	install -Dm755 app/mango-settings -t $(LIB)
	install -Dm644 app/mango_conf.py app/mango_source.py app/catalog.json -t $(LIB)
	install -d $(DESTDIR)$(PREFIX)/bin
	ln -sf ../lib/mango-settings/mango-settings $(DESTDIR)$(PREFIX)/bin/mango-settings
	install -Dm644 data/$(ID).desktop -t $(SHARE)/applications
	install -Dm644 data/$(ID).svg -t $(SHARE)/icons/hicolor/scalable/apps
	install -Dm644 LICENSE -t $(SHARE)/licenses/mango-settings

uninstall:
	rm -rf $(LIB) $(SHARE)/licenses/mango-settings
	rm -f $(DESTDIR)$(PREFIX)/bin/mango-settings $(SHARE)/applications/$(ID).desktop
	rm -f $(SHARE)/icons/hicolor/scalable/apps/$(ID).svg

test:
	python3 tests/test_mango_settings.py

.PHONY: install uninstall test
