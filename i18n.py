"""Offline bilingual catalogue. Stable source keys; no machine translation at runtime."""
import json,re
from pathlib import Path
_catalog=json.loads(Path(__file__).with_name('translations.json').read_text(encoding='utf-8'))
_language='sv'
def set_language(lang):
    global _language
    if lang not in ('sv','en'):raise ValueError(lang)
    _language=lang
def language():return _language
def t(key,*args):
    row=_catalog.get(key,{})
    result=row.get(_language,key)
    return result.format(*args) if args else result

def switch_text(text,previous):
    """Translate a static widget label after a language change."""
    for k,row in _catalog.items():
        if row.get(previous,k)==text:
            return row.get(_language,k)
    return text

def install_qt_language(app):
    from PySide6.QtCore import QTranslator, QLibraryInfo, QLocale
    old=getattr(app,'_printsim_translator',None)
    if old:app.removeTranslator(old)
    translator=QTranslator(app)
    if _language=='sv':
        translator.load('qtbase_sv',QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath))
        app.installTranslator(translator)
    app._printsim_translator=translator
    QLocale.setDefault(QLocale('sv_SE' if _language=='sv' else 'en_GB'))
