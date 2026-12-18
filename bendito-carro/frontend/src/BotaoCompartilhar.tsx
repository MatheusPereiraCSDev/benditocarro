import { useState } from "react";

type Props = {
  anuncio: string;
};

export default function BotaoCompartilhar({ anuncio }: Props) {
  const [aviso, setAviso] = useState("");

  function mostrar(msg: string) {
    setAviso(msg);
    setTimeout(() => setAviso(""), 3000);
  }

  async function compartilhar() {
    // 1) Menu nativo de compartilhamento (celular e alguns navegadores de PC)
    if (navigator.share) {
      try {
        await navigator.share({ text: anuncio });
        return;
      } catch (erro) {
        if (erro instanceof DOMException && erro.name === "AbortError") {
          return; // usuário fechou o menu
        }
      }
    }
    // 2) Alternativa: abre o WhatsApp para escolher os destinos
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