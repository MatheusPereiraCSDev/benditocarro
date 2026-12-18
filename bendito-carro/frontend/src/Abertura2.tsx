import { useEffect } from "react";

type Props = {
  aoTerminar: () => void;
};

export default function Abertura({ aoTerminar }: Props) {
  // Depois de 3,4 s a abertura termina sozinha
  useEffect(() => {
    const temporizador = setTimeout(aoTerminar, 3400);
    return () => clearTimeout(temporizador);
  }, [aoTerminar]);

  return (
    <div className="abertura" onClick={aoTerminar}>
      <div className="abertura-conteudo">
        <div className="abertura-palco">
          <div className="fumaca fumaca-1" />
          <div className="fumaca fumaca-2" />
          <div className="fumaca fumaca-3" />
          <div className="fumaca fumaca-4" />

          <div className="roda">
            <svg width="112" height="112" viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg">
              <circle cx="60" cy="60" r="54" fill="#1A1A1A" stroke="#2D2D2D" strokeWidth="4" />
              <circle cx="60" cy="60" r="48" fill="none" stroke="#333333" strokeWidth="2" strokeDasharray="8 6" />
              <circle cx="60" cy="60" r="37" fill="#F4F4F5" stroke="#FF6B00" strokeWidth="3.5" />
              <line x1="60" y1="26" x2="60" y2="94" stroke="#1F2937" strokeWidth="5" strokeLinecap="round" />
              <line x1="26" y1="60" x2="94" y2="60" stroke="#1F2937" strokeWidth="5" strokeLinecap="round" />
              <line x1="36" y1="36" x2="84" y2="84" stroke="#1F2937" strokeWidth="5" strokeLinecap="round" />
              <line x1="84" y1="36" x2="36" y2="84" stroke="#1F2937" strokeWidth="5" strokeLinecap="round" />
              <path d="M84 44 A28 28 0 0 1 84 76" fill="none" stroke="#FF6B00" strokeWidth="7" strokeLinecap="round" />
              <circle cx="60" cy="60" r="12" fill="#FF6B00" />
              <circle cx="60" cy="60" r="5" fill="#FFFFFF" />
            </svg>
          </div>

          <div className="chao" />
        </div>

        <div className="abertura-textos">
          <div className="abertura-nome">Bendito</div>
          <div className="abertura-sub">CARROS</div>
        </div>
      </div>
    </div>
  );
}