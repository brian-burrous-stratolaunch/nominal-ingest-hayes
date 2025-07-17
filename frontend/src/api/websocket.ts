// Centralized WebSocket connection and message handling for the app

export type WebSocketMessageHandler = (data: string) => void;

export function createWebSocket(onMessage: WebSocketMessageHandler, onError?: () => void): WebSocket {
  const wsProtocol = window.location.protocol === 'https:' ? 'wss' : 'ws';
  const wsHost = window.location.host;
  const wsUrl = `${wsProtocol}://${wsHost}/ws`;
  const ws = new WebSocket(wsUrl);

  ws.onmessage = (event) => {
    try {
      const data = typeof event.data === 'string' ? event.data : '';
      onMessage(data);
    } catch (e) {
      // Ignore parse errors
    }
  };

  ws.onerror = () => {
    if (onError) onError();
  };

  return ws;
}
