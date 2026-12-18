import { useEffect } from "react";
import type { Carro } from "./api";
import { dataCurta, moeda } from "./formatar";

type Props = {
  carros: Carro[];
  aoFechar: () => void;
};

export default function Historico({ carros, aoFechar }: Props) {
  // Fecha o popup ao apertar Esc
  useEffect(() => {
    function aoTeclar(evento: KeyboardEvent) {
      if (evento.key === "Escape") {
        aoFechar();
      }
    }

    window.addEventListener("keydown", aoTeclar);
    return () => window.removeEventListener("keydown", aoTeclar);
  }, [aoFechar]);

  return (
    <div className="sobreposicao" onClick={aoFechar}>
      <div
        className="janela"
        role="dialog"
        aria-modal="true"
        aria-label="Histórico de carros"
        onClick={(evento) => evento.stopPropagation()}
      >
        <div className="janela-topo">
          <div>
            <h2 className="janela-titulo">Histórico de carros</h2>
            <p className="janela-subtitulo">
              Cada carro fica guardado por 7 dias.
            </p>
          </div>
          <button className="fechar" onClick={aoFechar} aria-label="Fechar">
            ×
          </button>
        </div>

        {carros.length === 0 ? (
          <p className="vazio">Nenhum carro ainda. Gere seu primeiro anúncio!</p>
        ) : (
          <ul className="lista">
            {carros.map((carro) => (
              <li key={carro.id} className="item">
                <div className="item-topo">
                  <strong>{carro.modelo}</strong>
                  <span className="item-ano">{carro.ano}</span>
                </div>

                <div className="item-info">Fornecedor: {carro.fornecedor}</div>

                <div className="item-precos">
                  <span>Custo {moeda(carro.preco_custo)}</span>
                  <span>Margem {moeda(carro.margem)}</span>
                  <span className="item-final">{moeda(carro.preco_final)}</span>
                </div>

                <div className="item-info">
                  Expira em {dataCurta(carro.expira_em)}
                </div>

                {carro.texto_anuncio && (
                  <details className="item-anuncio">
                    <summary>Ver anúncio</summary>
                    <p>{carro.texto_anuncio}</p>
                  </details>
                )}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}