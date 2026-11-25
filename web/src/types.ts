export interface ArticleRef {
  title: string | null;
  authors: string[];
  year: number | null;
  doi: string | null;
  arxiv_id: string | null;
  ads_bibcode: string | null;
  ascl_id: string | null;
  url: string;
  source: string;
  bibtex: string | null;
}

export interface DocLink {
  label: string;
  url: string;
  kind: 'readthedocs' | 'docs_site' | 'github_docs' | 'api_spec' | 'homepage';
}

export interface ExampleLink {
  label: string;
  url: string;
  kind: 'examples_dir' | 'notebooks_dir' | 'tutorials_dir' | 'colab' | 'binder' | 'demo';
}

export interface ToolEntry {
  id: string;
  name: string;
  full_name: string;
  url: string;
  fork_url: string | null;
  is_fork_of_upstream: boolean;
  is_private: boolean;
  owner: string;
  description: string | null;
  readme_summary: string | null;
  quickstart_snippet: string | null;
  primary_language: string | null;
  language_color: string | null;
  license: string | null;
  stars: number;
  forks: number;
  pushed_at: string | null;
  archived: boolean;
  topics: string[];
  primary_domain: string;
  secondary_domains: string[];
  stack_layer: 'L0' | 'L1' | 'L2' | 'L3' | 'L4' | 'L5';
  ecosystems: string[];
  tags: string[];
  is_astro_core: boolean;
  docs: DocLink[];
  has_readthedocs: boolean;
  readthedocs_url: string | null;
  articles: ArticleRef[];
  bibtex: string | null;
  examples: ExampleLink[];
  build_specs: string[];
  source: 'github_census' | 'curated';
  related_tools: string[];
}

export interface GraphNode {
  id: string;
  label: string;
  kind: 'domain' | 'tool';
  domain: string;
  layer: string | null;
  stars: number;
  is_astro_core: boolean;
  has_docs: boolean;
  has_rtd: boolean;
  has_paper: boolean;
  has_examples: boolean;
  x: number;
  y: number;
}

export interface GraphEdge {
  source: string;
  target: string;
  kind: 'primary_domain' | 'secondary_domain' | 'related_tool';
  weight: number;
}

export interface DomainMeta {
  id: string;
  name: string;
  short_name: string;
  color: string;
  description: string;
}

export interface LayerMeta {
  id: 'L0' | 'L1' | 'L2' | 'L3' | 'L4' | 'L5';
  level: number;
  slug: string;
  name: string;
  short_name: string;
  description: string;
}

export interface CatalogStats {
  total_tools: number;
  astro_core_tools: number;
  with_readthedocs: number;
  with_docs: number;
  with_papers: number;
  with_examples: number;
  with_quickstart: number;
  domain_counts: Record<string, number>;
  astro_domain_counts: Record<string, number>;
  layer_counts: Record<string, number>;
  top_languages: Record<string, number>;
  graph_nodes: number;
  graph_edges: number;
}

export interface Catalog {
  generated_at: string;
  source_account: string;
  taxonomy: {
    version: string;
    domains: DomainMeta[];
    layers: LayerMeta[];
    ecosystems: { name: string; keywords: string[] }[];
  };
  stats: CatalogStats;
  tools: ToolEntry[];
  graph: {
    nodes: GraphNode[];
    edges: GraphEdge[];
  };
}

export type ViewMode = 'graph' | 'stack' | 'catalog';
export type GraphLayout = 'constellation' | 'layers';
