import { useCallback, useEffect, useState } from "react";
import type { ChangeEvent } from "react";
import Abertura from "./Abertura2";
import Historico from "./Historico2";
import {
  enviarImagem,
  gerarAnuncio,
  gerarNovamente,
  listarCarros,
  type AnuncioGerado,
  type Carro,
} from "./api";
import { moeda, paraNumero } from "./formatar";
import "./App.css";

// Margem usada quando o campo fica vazio
const MARGEM_PADRAO = 1500;

// Mesmos limites do servidor
const TIPOS_IMAGEM = ["image/jpeg", "image/png", "image/webp"];
const TAMANHO_MAXIMO = 5 * 1024 * 1024;

// Área de transferência e Web Share funcionam de forma mais confiável com PNG
async function paraPng(arquivo: File): Promise<Blob> {
  if (arquivo.type === "image/png") return arquivo;

  const bitmap = await createImageBitmap(arquivo);
  const canvas = document.createElement("canvas");
  canvas.width = bitmap.width;
  canvas.height = bitmap.height;
  canvas.getContext("2d")?.drawImage(bitmap, 0, 0);
  bitmap.close();

  return new Promise((resolver, rejeitar) => {
    canvas.toBlob(
      (blob) => (blob ? resolver(blob) : rejeitar(new Error("Falha ao converter"))),
      "image/png"
    );
  });
}

export default function App() {
  const [mostrarAbertura, setMostrarAbertura] = useState(true);
  const [historicoAberto, setHistoricoAberto] = useState(false);
  const [carros, setCarros] = useState<Carro[]>([]);

  const [informacoes, setInformacoes] = useState("");
  const [margem, setMargem] = useState("");
  const [resultado, setResultado] = useState<AnuncioGerado | null>(null);

  const [imagem, setImagem] = useState<File | null>(null);
  const [previa, setPrevia] = useState<string | null>(null);
  const [enviandoImagem, setEnviandoImagem] = useState(false);

  const [carregando, setCarregando] = useState(false);
  const [erro, setErro] = useState("");
  const [erroResultado, setErroResultado] = useState("");
  const [aviso, setAviso] = useState("");
  const [copiado, setCopiado] = useState(false);

  const fecharAbertura = useCallback(() => setMostrarAbertura(false), []);

  // Cria a pré-visualização e libera a memória quando a imagem muda
  useEffect(() => {
    if (!imagem) {
      setPrevia(null);
      return;
    }
    const url = URL.createObjectURL(imagem);
    setPrevia(url);
    return () => URL.revokeObjectURL(url);
  }, [imagem]);

  // Busca o histórico (usado no contador do botão e no popup)
  const carregarHistorico = useCallback(async () => {
    try {
      setCarros(await listarCarros());
    } catch {
      // Servidor desligado: o contador fica em 0 e o erro aparece ao gerar
    }
  }, []);

  useEffect(() => {
    carregarHistorico();
  }, [carregarHistorico]);

  async function aoGerar() {
    setErro("");
    setErroResultado("");
    setAviso("");

    if (!informacoes.trim()) {
      setErro("Cole os dados do veículo antes de gerar.");
      return;
    }

    const valorMargem =
      margem.trim() === "" ? MARGEM_PADRAO : paraNumero(margem);

    if (valorMargem === null) {
      setErro("Margem inválida. Use um valor como 1500 ou 1.500,00.");
      return;
    }

    setCarregando(true);

    try {
      setResultado(await gerarAnuncio(informacoes, valorMargem));
      setImagem(null); // novo carro: a imagem anterior não vale mais
      carregarHistorico();
    } catch (e) {
      setErro(e instanceof Error ? e.message : "Algo deu errado.");
    } finally {
      setCarregando(false);
    }
  }

  async function aoGerarNovamente() {
    if (!resultado) return;

    setErroResultado("");
    setAviso("");
    setCarregando(true);

    try {
      const carro = await gerarNovamente(resultado.id, informacoes);

      setResultado({
        id: carro.id,
        anuncio: carro.texto_anuncio ?? "",
        // A API pode devolver o valor como texto ("55999.00")
        preco_final: Number(carro.preco_final),
      });
      carregarHistorico();
    } catch (e) {
      setErroResultado(e instanceof Error ? e.message : "Algo deu errado.");
    } finally {
      setCarregando(false);
    }
  }

  async function aoEscolherImagem(evento: ChangeEvent<HTMLInputElement>) {
    const arquivo = evento.target.files?.[0];
    evento.target.value = ""; // permite escolher o mesmo arquivo de novo

    if (!arquivo || !resultado) return;

    setErroResultado("");
    setAviso("");

    if (!TIPOS_IMAGEM.includes(arquivo.type)) {
      setErroResultado("Envie uma imagem JPG, PNG ou WEBP.");
      return;
    }

    if (arquivo.size > TAMANHO_MAXIMO) {
      setErroResultado("A imagem passa de 5 MB.");
      return;
    }

    // Converte WEBP para PNG na seleção para evitar falhas no WhatsApp / Web Share
    let arquivoPronto = arquivo;
    if (arquivo.type === "image/webp") {
      try {
        const pngBlob = await paraPng(arquivo);
        const nomePng = arquivo.name.replace(/\.webp$/i, ".png");
        arquivoPronto = new File([pngBlob], nomePng, { type: "image/png" });
      } catch {
        // Se falhar a conversão, segue com o arquivo original
      }
    }

    setImagem(arquivoPronto);
    setEnviandoImagem(true);

    try {
      await enviarImagem(resultado.id, arquivoPronto);
      carregarHistorico();
    } catch (e) {
      // A imagem continua disponível para compartilhar mesmo sem salvar
      setErroResultado(
        e instanceof Error
          ? `${e.message} (você ainda pode compartilhar a imagem.)`
          : "Não foi possível salvar a imagem."
      );
    } finally {
      setEnviandoImagem(false);
    }
  }

  async function copiar() {
    if (!resultado) return;

    setErroResultado("");

    try {
      await navigator.clipboard.writeText(resultado.anuncio);
      setCopiado(true);
      setTimeout(() => setCopiado(false), 2000);
    } catch {
      setErroResultado(
        "Não foi possível copiar. Selecione o texto e copie manualmente."
      );
    }
  }

  async function compartilhar() {
    if (!resultado) return;

    setErroResultado("");
    setAviso("");

    const ehCelular = window.matchMedia("(pointer: coarse)").matches;
    const texto = resultado.anuncio;

    // 1) CELULAR: menu nativo com imagem + texto
    if (ehCelular) {
      if (!navigator.share) {
        if (imagem) {
          setErroResultado(
            "O navegador bloqueou o envio da imagem porque o site não está em HTTPS (em http://IP o celular não permite compartilhar arquivos)."
          );
          return;
        }
      } else {
        try {
          if (imagem) {
            const dadosCompletos: ShareData = { files: [imagem], text: texto };

            if (navigator.canShare?.(dadosCompletos)) {
              await navigator.share(dadosCompletos);
              return;
            }

            // Fallback: alguns navegadores aceitam { files } no canShare e ainda enviam text
            if (navigator.canShare?.({ files: [imagem] })) {
              await navigator.clipboard?.writeText(texto).catch(() => {});
              await navigator.share({ files: [imagem], text: texto });
              return;
            }

            setErroResultado(
              "Este navegador não permite compartilhar imagens diretamente. Baixe ou anexe a foto manualmente no WhatsApp."
            );
            return;
          }

          await navigator.share({ text: texto });
          return;
        } catch (e) {
          if (e instanceof DOMException && e.name === "AbortError") {
            return; // usuário fechou o menu
          }
          if (imagem) {
            setErroResultado(
              "Não foi possível compartilhar a imagem pelo menu do celular. Verifique se o site está aberto em HTTPS."
            );
            return;
          }
        }
      }
    }

    // 2) COMPUTADOR: wa.me não aceita imagem por URL, então copia a foto para colar com Ctrl+V
    if (imagem) {
      try {
        await navigator.clipboard.write([
          new ClipboardItem({ "image/png": paraPng(imagem) }),
        ]);
        setAviso(
          "Imagem copiada! Quando a conversa abrir no WhatsApp, clique na caixa de mensagem e aperte Ctrl+V para anexar a foto."
        );
      } catch {
        setErroResultado(
          "Não foi possível copiar a imagem (o navegador exige localhost ou HTTPS). Anexe a foto manualmente no WhatsApp."
        );
      }
    }

    window.open(
      `https://wa.me/?text=${encodeURIComponent(texto)}`,
      "_blank",
      "noopener,noreferrer"
    );
  }

  function limpar() {
    setInformacoes("");
    setMargem("");
    setResultado(null);
    setImagem(null);
    setErro("");
    setErroResultado("");
    setAviso("");
  }

  // A abertura aparece sempre que a página abre (e ao clicar no link do rodapé)
  if (mostrarAbertura) {
    return <Abertura aoTerminar={fecharAbertura} />;
  }

  return (
    <div className="pagina">
      <header className="cabecalho">
        <div className="logo">
          <div className="logo-nome">Bendito</div>
          <div className="logo-sub">CARROS</div>
        </div>

        <button className="botao-historico" onClick={() => setHistoricoAberto(true)}>
          <svg width="18" height="18" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
            <path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8" fill="none" stroke="#FF6B00" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M3 3v5h5" fill="none" stroke="#FF6B00" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M12 7v5l4 2" fill="none" stroke="#FF6B00" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <span>HISTÓRICO DE CARROS</span>
          <span className="contador">{carros.length}</span>
        </button>
      </header>

      <main className="principal">
        <section className="cartao">
          <div className="caixa-texto">
            <textarea
              className="campo-texto"
              placeholder="COLE SEU TEXTO AQUI"
              aria-label="Dados do veículo"
              value={informacoes}
              onChange={(evento) => setInformacoes(evento.target.value)}
            />
            <div className="caixa-rodape">
              <span className="dica">
                Cole o anúncio do fornecedor do jeito que veio. A IA identifica
                modelo, ano, preço pedido, FIPE, km e opcionais.
              </span>
              <button className="botao-limpar" onClick={limpar}>
                Limpar
              </button>
            </div>
          </div>

          <label className="campo-margem">
            <span className="campo-margem-rotulo">MARGEM DE LUCRO</span>
            <span className="campo-margem-entrada">
              <span className="campo-margem-prefixo">R$</span>
              <input
                type="text"
                inputMode="decimal"
                placeholder="1.500,00 (padrão)"
                value={margem}
                onChange={(evento) => setMargem(evento.target.value)}
              />
            </span>
          </label>

          <button className="botao-gerar" onClick={aoGerar} disabled={carregando}>
            <span>{carregando ? "GERANDO..." : "GERAR ANÚNCIO"}</span>
            {!carregando && (
              <svg width="20" height="20" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                <path d="M5 12h14" fill="none" stroke="#FFFFFF" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
                <path d="m12 5 7 7-7 7" fill="none" stroke="#FFFFFF" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            )}
          </button>

          {erro && <div className="erro">{erro}</div>}
        </section>

        {resultado && (
          <section className="cartao">
            <div className="resultado-topo">
              <span className="resultado-titulo">ANÚNCIO PRONTO</span>
              <span className="resultado-preco">{moeda(resultado.preco_final)}</span>
            </div>

            {previa && (
              <img
                className="imagem-previa"
                src={previa}
                alt="Foto do veículo"
              />
            )}

            <p className="resultado-texto">{resultado.anuncio}</p>

            <div className="resultado-acoes">
              <label className="botao-secundario botao-arquivo">
                {enviandoImagem
                  ? "ENVIANDO IMAGEM..."
                  : imagem
                    ? "TROCAR IMAGEM"
                    : "ADICIONAR IMAGEM"}
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  hidden
                  disabled={enviandoImagem}
                  onChange={aoEscolherImagem}
                />
              </label>
              <button className="botao-secundario" onClick={compartilhar}>
                COMPARTILHAR NO WHATSAPP
              </button>
              <button className="botao-secundario" onClick={copiar}>
                {copiado ? "COPIADO!" : "COPIAR ANÚNCIO"}
              </button>
              <button
                className="botao-secundario"
                onClick={aoGerarNovamente}
                disabled={carregando}
              >
                GERAR NOVAMENTE
              </button>
            </div>

            {erroResultado && <div className="erro">{erroResultado}</div>}
            {aviso && <p className="dica">{aviso}</p>}
          </section>
        )}
      </main>

      <footer className="rodape">
        <span>Bendito Carros © 2026</span>
        <button className="link-abertura" onClick={() => setMostrarAbertura(true)}>
          Ver animação de abertura
        </button>
      </footer>

      {historicoAberto && (
        <Historico carros={carros} aoFechar={() => setHistoricoAberto(false)} />
      )}
    </div>
  );
}