"""Conectores do Rio Brembo: um módulo por fonte oficial."""
from . import (anbima, b3, bcb_focus, bcb_ptax, bcb_sgs, bea, bls, fred, ibge_sidra, nyfed, tesouro,
               treasury)

CONECTORES = {
    "bcb_sgs": bcb_sgs, "bcb_focus": bcb_focus, "bcb_ptax": bcb_ptax, "ibge_sidra": ibge_sidra,
    "tesouro": tesouro, "anbima": anbima, "b3": b3, "fred": fred, "bls": bls, "bea": bea,
    "treasury": treasury, "nyfed": nyfed,
}
