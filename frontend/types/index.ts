// Translation task status
export type TaskStatus = 'pending' | 'processing' | 'completed' | 'failed';

export interface TranslationTask {
  id: string;
  arxivId: string;
  status: TaskStatus;
  progress: number;
  createdAt: string;
}

export interface ApiResponse<T> {
  success: boolean;
  data: T;
  error?: string;
}

// Check translation response
export interface PaperMetadata {
  title?: string;
  authors?: string[];
  abstract?: string;
}

export interface CheckTranslationResponse {
  exists: boolean;
  arxiv_id: string;
  pdf_path?: string;
  metadata?: PaperMetadata;
}

// Start translation request/response
export interface StartTranslationRequest {
  arxiv_url: string;
  high_quality: boolean;
  model?: string;
  sdk?: 'openai' | 'anthropic' | null;
}

export interface StartTranslationResponse {
  task_id: string;
  arxiv_id: string;
  status: string;
}

// Task status response
export interface TaskStatusResponse {
  task_id: string;
  arxiv_id: string;
  status: TaskStatus;
  progress: number;
  error?: string;
  output_path?: string;
}

// WebSocket message types
export type WSMessageType = 'output' | 'progress' | 'error' | 'complete';

export interface WSMessage {
  type: WSMessageType;
  data?: string;
  progress?: number;
  error?: string;
  output_path?: string;
}

// Model configuration
export interface ModelConfig {
  sdk: 'openai' | 'anthropic' | null;
  model: string;
  highQuality: boolean;
}

// WebSocket connection status
export type ConnectionStatus = 'disconnected' | 'connecting' | 'connected' | 'reconnecting';
