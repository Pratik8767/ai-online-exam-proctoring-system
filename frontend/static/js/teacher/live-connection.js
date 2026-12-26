/** A WebSocket that connects again by itself. */

const RECONNECT_DELAY_MS = 3000;

export class LiveConnection {
  /**
   * @param {string} path The address on this server.
   * @param {object} events
   * @param {() => void} events.onOpen Runs after every connection, also after an interruption.
   * @param {(message: object) => void} events.onMessage
   * @param {() => void} events.onLost
   */
  constructor(path, events) {
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    this.url = `${protocol}://${window.location.host}${path}`;
    this.events = events;
    this.connect();
  }

  connect() {
    const socket = new WebSocket(this.url);
    socket.addEventListener("open", () => this.events.onOpen());
    socket.addEventListener("message", (event) => this.events.onMessage(JSON.parse(event.data)));
    socket.addEventListener("close", () => {
      this.events.onLost();
      setTimeout(() => this.connect(), RECONNECT_DELAY_MS);
    });
  }
}
