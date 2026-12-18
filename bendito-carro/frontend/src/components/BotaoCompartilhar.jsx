import { useState } from "react";

export default function BotaoCompartilhar({ anuncio }) {
  const [aviso, setAviso] = useState("");

  function mostrar(msg) {
    setAviso(msg);
    setTimeout(() => setAviso(""), 3000);
  }

  async function compartilhar() {
    if (navigator.share) {
      try {
        await navigator.share({ text: anuncio });
        return;
      } catch (erro) {
        if (erro.name === "AbortError") return;
      }
    }
    window.open(
      `https://wa.me/?text=${encodeURIComponent(anuncio)}`,
      "_blank",
      "noopener,noreferrer"
    );
  }

  async function copiar() {
    try {
      await navigator.clipboard.writeText(anuncio);
      mostrar("Anúncio copiado!");
    } catch {
      mostrar("Não consegui copiar. Copie manualmente.");
    }
  }

  return (
    <div>
      <button type="button" onClick={compartilhar}>
        Compartilhar no WhatsApp
      </button>
      <button type="button" onClick={copiar}>
        Copiar anúncio
      </button>
      {aviso && <p>{aviso}</p>}
    </div>
  );
}