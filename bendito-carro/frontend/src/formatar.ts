const formatoMoeda = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
});

// 52000 -> "R$ 52.000,00"
export function moeda(valor: number): string {
  return formatoMoeda.format(valor);
}

// "2026-12-17T14:00:00Z" -> "17/12"
export function dataCurta(iso: string): string {
  return new Date(iso).toLocaleDateString("pt-BR", {
    day: "2-digit",
    month: "2-digit",
  });
}

// Converte "1.500,00" ou "1500" em número; devolve null se for inválido
export function paraNumero(texto: string): number | null {
  const limpo = texto
    .replace(/R\$\s*/i, "")
    .replace(/\s/g, "")
    .replace(/\./g, "")
    .replace(",", ".");

  if (!/^\d+(\.\d{1,2})?$/.test(limpo)) {
    return null;
  }

  return Number(limpo);
}