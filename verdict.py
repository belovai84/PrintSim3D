"""User-facing result classes. No numerical physics run is a print approval."""
from i18n import t
def verdict(state):
    return {'untested':(t('EJ TESTAT'), '#E5E7EB'),
            'fail':(t('UNDERKÄND MONTERING'), '#FFC8C8'),
            'warning':(t('VARNING – kontroll behövs'), '#FFE2A2'),
            'pass':(t('GODKÄND GEOMETRIKONTROLL'), '#BCEBCB')}[state]
