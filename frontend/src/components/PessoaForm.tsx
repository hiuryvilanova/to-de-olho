"use client";

import { FormEvent, useState } from "react";

export type PessoaFormData = {
  nome: string;
  apelidos: string;
  cidade: string;
  estado: string;
  cargo: string;
  empresa: string;
  partido: string;
  observacoes: string;
  keywords: string;
  twitter_handle: string;
  instagram_handle: string;
  youtube_handle: string;
};

type PessoaFormProps = {
  data: PessoaFormData;
  onChange: (field: keyof PessoaFormData, value: string) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  submitLabel?: string;
};

export function PessoaForm({ data, onChange, onSubmit, submitLabel = "Salvar" }: PessoaFormProps) {
  return (
    <form onSubmit={onSubmit} className="form">
      <label className="field">
        <span>Nome *</span>
        <input value={data.nome} onChange={(e) => onChange("nome", e.target.value)} required />
      </label>
      <label className="field">
        <span>Apelidos (vírgula)</span>
        <input value={data.apelidos} onChange={(e) => onChange("apelidos", e.target.value)} placeholder="João, JF" />
      </label>
      <label className="field">
        <span>Cidade</span>
        <input value={data.cidade} onChange={(e) => onChange("cidade", e.target.value)} />
      </label>
      <label className="field">
        <span>Estado (UF)</span>
        <input value={data.estado} onChange={(e) => onChange("estado", e.target.value)} maxLength={2} />
      </label>
      <label className="field">
        <span>Cargo</span>
        <input value={data.cargo} onChange={(e) => onChange("cargo", e.target.value)} />
      </label>
      <label className="field">
        <span>Empresa / Órgão</span>
        <input value={data.empresa} onChange={(e) => onChange("empresa", e.target.value)} />
      </label>
      <label className="field">
        <span>Partido</span>
        <input value={data.partido} onChange={(e) => onChange("partido", e.target.value)} />
      </label>
      <label className="field">
        <span>Palavras-chave</span>
        <input value={data.keywords} onChange={(e) => onChange("keywords", e.target.value)} placeholder="saúde, gestão" />
      </label>
      <div className="formSection">
        <p className="badge">Redes sociais</p>
        <label className="field">
          <span>Twitter / X</span>
          <input value={data.twitter_handle} onChange={(e) => onChange("twitter_handle", e.target.value)} placeholder="@usuario" />
        </label>
        <label className="field">
          <span>Instagram</span>
          <input value={data.instagram_handle} onChange={(e) => onChange("instagram_handle", e.target.value)} placeholder="@usuario" />
        </label>
        <label className="field">
          <span>YouTube</span>
          <input value={data.youtube_handle} onChange={(e) => onChange("youtube_handle", e.target.value)} placeholder="@canal" />
        </label>
      </div>
      <label className="field">
        <span>Observações</span>
        <input value={data.observacoes} onChange={(e) => onChange("observacoes", e.target.value)} />
      </label>
      <button className="btnPrimary" type="submit">{submitLabel}</button>
    </form>
  );
}

export function parsePessoaPayload(data: PessoaFormData) {
  const cleanHandle = (h: string) => {
    const v = h.trim();
    return v ? v.replace(/^@/, "") : undefined;
  };
  return {
    nome: data.nome,
    apelidos: data.apelidos.split(",").map((s) => s.trim()).filter(Boolean),
    cidade: data.cidade || undefined,
    estado: data.estado || undefined,
    cargo: data.cargo || undefined,
    empresa: data.empresa || undefined,
    partido: data.partido || undefined,
    observacoes: data.observacoes || undefined,
    palavras_chave: data.keywords.split(",").map((s) => s.trim()).filter(Boolean),
    twitter_handle: cleanHandle(data.twitter_handle),
    instagram_handle: cleanHandle(data.instagram_handle),
    youtube_handle: cleanHandle(data.youtube_handle),
  };
}

export const emptyPessoaForm: PessoaFormData = {
  nome: "",
  apelidos: "",
  cidade: "",
  estado: "",
  cargo: "",
  empresa: "",
  partido: "",
  observacoes: "",
  keywords: "",
  twitter_handle: "",
  instagram_handle: "",
  youtube_handle: "",
};
