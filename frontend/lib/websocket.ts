import type { ConnectionStatus, WSMessage } from '@/types';

const BACKEND_WS_URL = 'ws://localhost:8000';
const MAX_RECONNECT_ATTEMPTS = 5;
const INITIAL_RECONNECT_DELAY = 1000;

export type WSMessageHandler = (data: WSMessage) => void;
export type StatusChangeHandler = (status: ConnectionStatus) => void;

export class TranslateWebSocket {
  private url: string;
  private ws: WebSocket | null = null;
  private reconnectAttempts = 0;
  private reconnectTimeout: ReturnType<typeof setTimeout> | null = null;
  private onMessage: WSMessageHandler;
  private onStatusChange: StatusChangeHandler;
  private shouldReconnect = true;

  constructor(
    taskId: string,
    onMessage: WSMessageHandler,
    onStatusChange: StatusChangeHandler
  ) {
    this.url = `${BACKEND_WS_URL}/ws/translate/${taskId}`;
    this.onMessage = onMessage;
    this.onStatusChange = onStatusChange;
  }

  connect() {
    if (this.ws?.readyState === WebSocket.OPEN) return;

    this.onStatusChange('connecting');
    this.ws = new WebSocket(this.url);

    this.ws.onopen = () => {
      this.reconnectAttempts = 0;
      this.onStatusChange('connected');
    };

    this.ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data) as WSMessage;
        this.onMessage(data);

        if (data.type === 'complete' || data.type === 'error') {
          this.shouldReconnect = false;
        }
      } catch (e) {
        console.error('WebSocket parse error:', e);
      }
    };

    this.ws.onerror = () => {
      this.onStatusChange('disconnected');
    };

    this.ws.onclose = () => {
      this.ws = null;
      if (this.shouldReconnect && this.reconnectAttempts < MAX_RECONNECT_ATTEMPTS) {
        this.scheduleReconnect();
      } else {
        this.onStatusChange('disconnected');
      }
    };
  }

  private scheduleReconnect() {
    this.onStatusChange('reconnecting');
    const delay = INITIAL_RECONNECT_DELAY * Math.pow(2, this.reconnectAttempts);
    this.reconnectAttempts++;

    this.reconnectTimeout = setTimeout(() => {
      this.connect();
    }, delay);
  }

  close() {
    this.shouldReconnect = false;
    if (this.reconnectTimeout) {
      clearTimeout(this.reconnectTimeout);
      this.reconnectTimeout = null;
    }
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    this.onStatusChange('disconnected');
  }
}

export class WebSocketClient {
  private url: string;
  private ws: WebSocket | null = null;

  constructor(path: string) {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    this.url = `${protocol}//${window.location.host}/ws${path}`;
  }

  connect(onMessage: (data: unknown) => void) {
    if (this.ws) return;

    this.ws = new WebSocket(this.url);

    this.ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        onMessage(data);
      } catch (e) {
        console.error('WebSocket parse error:', e);
      }
    };

    this.ws.onclose = () => {
      this.ws = null;
    };
  }

  send(data: unknown) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data));
    }
  }

  close() {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }
}
