import { getCsrfToken } from "@/lib/csrf";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type LoginResponse = {
  access_token: string;
  usuario: {
    id: number;
    nome: string;
    email: string;
    papel: string;
  };
};

export type Pessoa = {
  id: number;
  nome: string;
  apelidos?: string[];
  cidade: string | null;
  estado?: string | null;
  cargo: string | null;
  empresa?: string | null;
  partido?: string | null;
  observacoes?: string | null;
  palavras_chave: string[];
  twitter_handle?: string | null;
  instagram_handle?: string | null;
  youtube_handle?: string | null;
  criado_em: string;
};

export type PessoaListResponse = {
  items: Pessoa[];
  total: number;
  page: number;
  per_page: number;
};

export type PessoaResumo = {
  pessoa: Pessoa;
  total_mencoes: number;
  mencoes_positivas: number;
  mencoes_negativas: number;
  mencoes_neutras: number;
  mencoes_mistas: number;
  score_reputacional: number;
  tema_dominante: string | null;
  fonte_mais_frequente: string | null;
  ultima_mencao: string | null;
  alertas_ativos: number;
  risco_geral: string;
};

export type TimelineItem = {
  mes: string;
  positivas: number;
  negativas: number;
  neutras: number;
  mistas: number;
  total: number;
};

export type TemaDistribuicao = {
  tema: string;
  count: number;
  percentual: number;
};

export type FonteDistribuicao = {
  fonte: string;
  confiabilidade: string;
  count: number;
};

export type Mencao = {
  id: number;
  pessoa_id: number;
  noticia_id: number;
  sentimento: string;
  sentimento_score: number | null;
  tema_principal: string | null;
  temas_secundarios: string[];
  risco: string | null;
  confianca_identificacao: string | null;
  trecho_relevante: string | null;
  palavras_criticas: string[];
  criado_em: string;
  noticia_titulo: string | null;
  noticia_url: string | null;
  noticia_data: string | null;
  fonte_nome: string | null;
  fonte_confiabilidade: string | null;
};

export type MencoesResponse = {
  items: Mencao[];
  total: number;
  page: number;
  per_page: number;
};

export type Noticia = {
  id: number;
  titulo: string;
  url: string;
  fonte_id: number;
  fonte_nome: string | null;
  fonte_confiabilidade: string | null;
  autor: string | null;
  data_publicacao: string | null;
  resumo: string | null;
  imagem_url: string | null;
  palavras_chave: string[];
  coletado_em: string;
  coletado_por: string | null;
};

export type NoticiasResponse = {
  items: Noticia[];
  total: number;
  page: number;
  per_page: number;
};

export type TarefaResponse = {
  id: number;
  pessoa_id: number;
  status: string;
  tipo: string | null;
  noticias_encontradas: number;
  noticias_novas: number;
  erro: string | null;
};

export type DashboardResumo = {
  pessoas_total: number;
  noticias_total: number;
  mencoes_total: number;
  alertas_ativos: number;
  tarefas_recentes: Array<{
    id: number;
    pessoa_id: number | null;
    status: string;
    tipo: string | null;
    noticias_encontradas: number;
    noticias_novas: number;
    erro: string | null;
    criado_em: string;
    concluido_em: string | null;
  }>;
};

export type AlertaItem = {
  id: number;
  pessoa_id: number;
  tipo: string | null;
  titulo: string;
  descricao: string | null;
  severidade: string | null;
  lido: boolean;
  criado_em: string;
};

export type AlertasResponse = {
  items: AlertaItem[];
  total: number;
  page?: number;
  per_page?: number;
};

export type FonteItem = {
  fonte_id: number;
  nome: string;
  confiabilidade: string;
  peso_atual: number;
  peso_sugerido: number;
  score_dinamico: number;
  mencoes_total: number;
};

export type RegraAlerta = {
  id: number;
  usuario_id: number;
  pessoa_id: number | null;
  nome: string;
  tipo: string;
  condicao: string | null;
  valor: number | null;
  ativa: boolean;
  descricao: string | null;
  criado_em: string;
};

export type FonteRankingItem = {
  fonte_id: number;
  nome: string;
  confiabilidade: string;
  peso_atual: number;
  mencoes_total: number;
  mencoes_positivas: number;
  mencoes_negativas: number;
  mencoes_alto_risco: number;
  score_dinamico: number;
  peso_sugerido: number;
};

export type V3ComparacaoItem = {
  pessoa_id: number;
  nome: string;
  cargo: string | null;
  cidade: string | null;
  total_mencoes: number;
  positivas: number;
  negativas: number;
  neutras: number;
  mistas: number;
  fontes_distintas: number;
  alto_risco: number;
  score_ierp: number;
  risco_geral: string;
  ranking: number;
};

export type V3GrafoNode = {
  id: string;
  label: string;
  tipo: "pessoa" | "noticia" | "fonte" | "tema";
};

export type V3GrafoEdge = {
  source: string;
  target: string;
  relacao: string;
  weight: number;
};

export type V3Narrativa = {
  tema: string;
  total_mencoes: number;
  polaridade: Record<string, number>;
  top_fontes: Array<{ nome: string; count: number }>;
};

export type PublicStats = {
  projeto: string;
  pessoas_monitoradas: number;
  noticias_coletadas: number;
  mencoes_identificadas: number;
};

export type GeoEstado = {
  estado: string;
  mencoes: number;
  percentual: number;
};

export type ComparativoTemporal = {
  mes_atual: { label: string; total: number; positivas: number; negativas: number; neutras: number; mistas: number; taxa_negativa: number };
  mes_anterior: { label: string; total: number; positivas: number; negativas: number; neutras: number; mistas: number; taxa_negativa: number };
  variacao_total: number;
  variacao_negativas: number;
  tendencia: string;
};

export type CuradoriaItem = {
  id: number;
  pessoa_id: number;
  sentimento: string;
  tema_principal: string | null;
  risco: string | null;
  confianca_identificacao: string | null;
  trecho_relevante: string | null;
  criado_em: string;
  noticia_titulo: string | null;
  noticia_url: string | null;
  fonte_nome: string | null;
};

async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let message = `Erro HTTP ${response.status}`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body.detail) message = body.detail;
    } catch {
      // ignore parse errors
    }
    throw new Error(message);
  }
  return (await response.json()) as T;
}

function authHeaders(token?: string | null, json = false): HeadersInit {
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (json) headers["Content-Type"] = "application/json";
  return headers;
}

async function apiFetch(
  path: string,
  init: RequestInit = {},
  token?: string | null,
): Promise<Response> {
  const headers = new Headers(init.headers);
  const extra = authHeaders(token, false) as Record<string, string>;
  Object.entries(extra).forEach(([k, v]) => headers.set(k, v));
  if (init.body && typeof init.body === "string" && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const method = (init.method || "GET").toUpperCase();
  if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
    const csrf = getCsrfToken();
    if (csrf) headers.set("X-CSRF-Token", csrf);
  }
  return fetch(`${API_URL}${path}`, { ...init, headers, credentials: "include" });
}

export async function fetchCsrfToken(): Promise<void> {
  await fetch(`${API_URL}/api/auth/csrf`, { credentials: "include" });
}

export async function esqueciSenha(email: string): Promise<{ message: string; dev_token?: string | null }> {
  const response = await apiFetch("/api/auth/esqueci-senha", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
  return parseResponse(response);
}

export async function redefinirSenha(token: string, senhaNova: string): Promise<{ message: string }> {
  const response = await apiFetch("/api/auth/redefinir-senha", {
    method: "POST",
    body: JSON.stringify({ token, senha_nova: senhaNova }),
  });
  return parseResponse(response);
}

export async function backfillMeilisearch(): Promise<{ message: string; indexed: number }> {
  const response = await apiFetch("/api/search/backfill", { method: "POST" });
  return parseResponse(response);
}

export async function logoutApi(): Promise<void> {
  await apiFetch("/api/auth/logout", { method: "POST" });
}

export async function login(email: string, senha: string): Promise<LoginResponse> {
  const response = await apiFetch("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, senha }),
  });
  return parseResponse<LoginResponse>(response);
}

export async function register(
  nome: string,
  email: string,
  senha: string,
): Promise<LoginResponse> {
  const response = await apiFetch("/api/auth/registro", {
    method: "POST",
    body: JSON.stringify({ nome, email, senha }),
  });
  return parseResponse<LoginResponse>(response);
}

export async function getMe(token?: string | null): Promise<LoginResponse["usuario"]> {
  const response = await apiFetch("/api/auth/me", {}, token);
  return parseResponse<LoginResponse["usuario"]>(response);
}

export async function getPublicStats(): Promise<PublicStats> {
  const response = await fetch(`${API_URL}/api/public/stats`);
  return parseResponse<PublicStats>(response);
}

export async function listPessoas(
  token?: string | null,
  page = 1,
  search = "",
): Promise<PessoaListResponse> {
  const params = new URLSearchParams({ page: String(page), per_page: "50" });
  if (search) params.set("search", search);
  const response = await apiFetch(`/api/pessoas/?${params}`, {}, token);
  return parseResponse<PessoaListResponse>(response);
}

export async function getPessoa(token: string | null | undefined, id: number): Promise<Pessoa> {
  const response = await apiFetch(`/api/pessoas/${id}`, {}, token);
  return parseResponse<Pessoa>(response);
}

export async function getPessoaResumo(token: string | null | undefined, id: number): Promise<PessoaResumo> {
  const response = await apiFetch(`/api/pessoas/${id}/resumo`, {}, token);
  return parseResponse<PessoaResumo>(response);
}

export async function getPessoaTimeline(token: string | null | undefined, id: number): Promise<{ items: TimelineItem[] }> {
  const response = await apiFetch(`/api/pessoas/${id}/timeline`, {}, token);
  return parseResponse<{ items: TimelineItem[] }>(response);
}

export async function getPessoaTemas(token: string | null | undefined, id: number): Promise<TemaDistribuicao[]> {
  const response = await apiFetch(`/api/pessoas/${id}/temas`, {}, token);
  return parseResponse<TemaDistribuicao[]>(response);
}

export async function getPessoaFontesDist(token: string | null | undefined, id: number): Promise<FonteDistribuicao[]> {
  const response = await apiFetch(`/api/pessoas/${id}/fontes-dist`, {}, token);
  return parseResponse<FonteDistribuicao[]>(response);
}

export async function getMencoes(
  token: string | null | undefined,
  pessoaId: number,
  page = 1,
  sentimento?: string,
): Promise<MencoesResponse> {
  const params = new URLSearchParams({ page: String(page), per_page: "20" });
  if (sentimento) params.set("sentimento", sentimento);
  const response = await apiFetch(`/api/pessoas/${pessoaId}/mencoes?${params}`, {}, token);
  return parseResponse<MencoesResponse>(response);
}

export async function createPessoa(
  token: string | null | undefined,
  payload: {
    nome: string;
    apelidos?: string[];
    cidade?: string;
    estado?: string;
    cargo?: string;
    empresa?: string;
    partido?: string;
    observacoes?: string;
    palavras_chave?: string[];
    twitter_handle?: string;
    instagram_handle?: string;
    youtube_handle?: string;
  },
): Promise<Pessoa> {
  const response = await apiFetch("/api/pessoas/", {
    method: "POST",
    body: JSON.stringify({
      nome: payload.nome,
      apelidos: payload.apelidos || [],
      cidade: payload.cidade || null,
      estado: payload.estado || null,
      cargo: payload.cargo || null,
      empresa: payload.empresa || null,
      partido: payload.partido || null,
      observacoes: payload.observacoes || null,
      palavras_chave: payload.palavras_chave || [],
      twitter_handle: payload.twitter_handle || null,
      instagram_handle: payload.instagram_handle || null,
      youtube_handle: payload.youtube_handle || null,
    }),
  }, token);
  return parseResponse<Pessoa>(response);
}

export async function triggerColeta(
  token: string | null | undefined,
  pessoaId: number,
): Promise<{ tarefa_id: number; task_id: string; status: string }> {
  const response = await apiFetch(`/api/coleta/pessoa/${pessoaId}`, { method: "POST" }, token);
  return parseResponse<{ tarefa_id: number; task_id: string; status: string }>(response);
}

export async function getTarefa(token: string | null | undefined, tarefaId: number): Promise<TarefaResponse> {
  const response = await apiFetch(`/api/coleta/tarefas/${tarefaId}`, {}, token);
  return parseResponse<TarefaResponse>(response);
}

export async function getDashboardResumo(token?: string | null): Promise<DashboardResumo> {
  const response = await apiFetch("/api/dashboard/resumo", {}, token);
  return parseResponse<DashboardResumo>(response);
}

export async function getAlertas(
  token?: string | null,
  opts?: { apenasNaoLidos?: boolean; severidade?: string; pessoaId?: number; page?: number },
): Promise<AlertasResponse> {
  const params = new URLSearchParams();
  if (opts?.apenasNaoLidos) params.set("apenas_nao_lidos", "true");
  if (opts?.severidade) params.set("severidade", opts.severidade);
  if (opts?.pessoaId) params.set("pessoa_id", String(opts.pessoaId));
  if (opts?.page) params.set("page", String(opts.page));
  params.set("per_page", "20");
  const query = params.toString() ? `?${params}` : "";
  const response = await apiFetch(`/api/alertas${query}`, {}, token);
  return parseResponse<AlertasResponse>(response);
}

export async function listNoticias(
  token?: string | null,
  page = 1,
  search = "",
): Promise<NoticiasResponse> {
  const params = new URLSearchParams({ page: String(page), per_page: "20" });
  if (search) params.set("search", search);
  const response = await apiFetch(`/api/noticias/?${params}`, {}, token);
  return parseResponse<NoticiasResponse>(response);
}

export async function getFontesRanking(token?: string | null): Promise<FonteRankingItem[]> {
  const response = await apiFetch("/api/fontes/ranking/dinamico", {}, token);
  return parseResponse<FonteRankingItem[]>(response);
}

export async function marcarAlertaLido(alertaId: number, token?: string | null): Promise<void> {
  const response = await apiFetch(`/api/alertas/${alertaId}/lido`, { method: "PUT" }, token);
  await parseResponse<{ message: string }>(response);
}

export async function marcarTodosAlertasLidos(
  pessoaId?: number,
  token?: string | null,
): Promise<{ total_atualizados: number }> {
  const query = pessoaId ? `?pessoa_id=${pessoaId}` : "";
  const response = await apiFetch(`/api/alertas/marcar-todos-lidos${query}`, { method: "PUT" }, token);
  return parseResponse<{ total_atualizados: number }>(response);
}

export async function getV3Comparar(
  token: string | null | undefined,
  pessoaIds: number[],
): Promise<{ items: V3ComparacaoItem[] }> {
  const response = await apiFetch("/api/v3/comparar", {
    method: "POST",
    body: JSON.stringify({ pessoa_ids: pessoaIds }),
  }, token);
  return parseResponse<{ items: V3ComparacaoItem[] }>(response);
}

export async function getV3Grafo(
  token: string | null | undefined,
  pessoaIdsCsv = "",
): Promise<{ nodes: V3GrafoNode[]; edges: V3GrafoEdge[]; stats: Record<string, number> }> {
  const query = pessoaIdsCsv ? `?pessoa_ids=${encodeURIComponent(pessoaIdsCsv)}` : "";
  const response = await apiFetch(`/api/v3/grafo${query}`, {}, token);
  return parseResponse<{ nodes: V3GrafoNode[]; edges: V3GrafoEdge[]; stats: Record<string, number> }>(
    response,
  );
}

export async function getV3Narrativas(
  token: string | null | undefined,
  pessoaId?: number,
): Promise<{ items: V3Narrativa[] }> {
  const query = pessoaId ? `?pessoa_id=${pessoaId}` : "";
  const response = await apiFetch(`/api/v3/narrativas${query}`, {}, token);
  return parseResponse<{ items: V3Narrativa[] }>(response);
}

export async function listPessoasComResumo(
  token?: string | null,
  page = 1,
  search = "",
): Promise<PessoaResumo[]> {
  const params = new URLSearchParams({ page: String(page), per_page: "20" });
  if (search) params.set("search", search);
  const response = await apiFetch(`/api/pessoas/com-resumo?${params}`, {}, token);
  return parseResponse<PessoaResumo[]>(response);
}

export async function updatePessoa(
  token: string | null | undefined,
  id: number,
  payload: Partial<{
    nome: string;
    apelidos: string[];
    cidade: string;
    estado: string;
    cargo: string;
    empresa: string;
    partido: string;
    observacoes: string;
    palavras_chave: string[];
    twitter_handle: string;
    instagram_handle: string;
    youtube_handle: string;
  }>,
): Promise<Pessoa> {
  const response = await apiFetch(`/api/pessoas/${id}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  }, token);
  return parseResponse<Pessoa>(response);
}

export async function deletePessoa(token: string | null | undefined, id: number): Promise<void> {
  const response = await apiFetch(`/api/pessoas/${id}`, { method: "DELETE" }, token);
  if (!response.ok) await parseResponse(response);
}

export async function updateMe(
  token: string | null | undefined,
  payload: { nome?: string; email?: string; senha_atual?: string; senha_nova?: string },
): Promise<LoginResponse["usuario"]> {
  const response = await apiFetch("/api/auth/me", {
    method: "PUT",
    body: JSON.stringify(payload),
  }, token);
  return parseResponse<LoginResponse["usuario"]>(response);
}

export async function exportRelatorioPdf(token: string | null | undefined, pessoaId: number): Promise<Blob> {
  const response = await apiFetch(`/api/relatorios/pessoa/${pessoaId}/pdf`, {}, token);
  if (!response.ok) throw new Error(`Erro HTTP ${response.status}`);
  return response.blob();
}

export async function aplicarPesosFontes(token?: string | null): Promise<{ fontes_atualizadas: number }> {
  const response = await apiFetch("/api/fontes/ranking/aplicar-sugestoes", { method: "POST" }, token);
  return parseResponse<{ fontes_atualizadas: number }>(response);
}

export async function listRegrasAlerta(token?: string | null): Promise<RegraAlerta[]> {
  const response = await apiFetch("/api/regras-alerta/", {}, token);
  return parseResponse<RegraAlerta[]>(response);
}

export async function createRegraAlerta(
  token: string | null | undefined,
  payload: Omit<RegraAlerta, "id" | "usuario_id" | "criado_em">,
): Promise<RegraAlerta> {
  const response = await apiFetch("/api/regras-alerta/", {
    method: "POST",
    body: JSON.stringify(payload),
  }, token);
  return parseResponse<RegraAlerta>(response);
}

export async function deleteRegraAlerta(token: string | null | undefined, id: number): Promise<void> {
  const response = await apiFetch(`/api/regras-alerta/${id}`, { method: "DELETE" }, token);
  if (!response.ok) await parseResponse(response);
}

export async function getGeoEstados(token?: string | null): Promise<GeoEstado[]> {
  const response = await apiFetch("/api/analytics/geo/estados", {}, token);
  return parseResponse<GeoEstado[]>(response);
}

export async function getComparativoTemporal(
  token: string | null | undefined,
  pessoaId: number,
): Promise<ComparativoTemporal> {
  const response = await apiFetch(`/api/analytics/pessoas/${pessoaId}/comparativo-temporal`, {}, token);
  return parseResponse<ComparativoTemporal>(response);
}

export async function getCuradoriaPendentes(
  token?: string | null,
  page = 1,
): Promise<{ items: CuradoriaItem[]; total: number; page: number; per_page: number }> {
  const response = await apiFetch(`/api/curadoria/pendentes?page=${page}&per_page=20`, {}, token);
  return parseResponse(response);
}

export async function validarMencao(
  token: string | null | undefined,
  mencaoId: number,
  validada: boolean,
): Promise<void> {
  const response = await apiFetch(`/api/curadoria/mencoes/${mencaoId}/validar`, {
    method: "PUT",
    body: JSON.stringify({ validada }),
  }, token);
  await parseResponse(response);
}
