import { useState } from "react";
import BotaoCompartilhar from "./BotaoCompartilhar";

const API = "http://localhost:8000";

type Resultado = {
  id: number;
  anuncio: string;
  preco_final: number;
};

export default function GerarAnuncio() {
  const [texto, setTexto] = useState("");
  const [margem, setMargem] = useState("1500");
  const [carregando, setCarregando] = useState(false);
  const [erro, setErro] = useState("");
  const [resultado, setResultado] = useState<Resultado | null>(null);

  async function gerar() {
    setErro("");
    setResultado(null);
    setCarregando(true);

    try {
      const resposta = await fetch(`${API}/anuncios/gerar`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ informacoes: texto, margem: Number(margem) }),
      });

      const dados = await resposta.json().catch(() => ({}));

      if (!resposta.ok) {
        setErro(
          typeof dados.detail === "string"
            ? dados.detail
            : "Erro ao gerar anúncio."
        );
        return;
      }

      setResultado(dados as Resultado);
    } catch {
      setErro("Erro ao gerar anúncio. Verifique a conexão com o servidor.");
    } finally {
      setCarregando(false);
    }
  }

  return (
    <div>
      <label>Informações do carro</label>
      <textarea
        value={texto}
        onChange={(e) => setTexto(e.target.value)}
        rows={8}
      />

      <label>Margem desejada (R$)</label>
      <input
        type="number"
        value={margem}
        onChange={(e) => setMargem(e.target.value)}
      />

      <button type="button" onClick={gerar} disabled={carregando}>
        {carregando ? "Gerando..." : "Gerar anúncio com IA"}
      </button>

      {erro && <p>{erro}</p>}

      {resultado && (
        <>
          <pre style={{ whiteSpace: "pre-wrap" }}>{resultado.anuncio}</pre>
          <BotaoCompartilhar anuncio={resultado.anuncio} />
        </>
      )}
    </div>
  );
}