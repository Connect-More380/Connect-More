const connection = document.getElementById("connection");
const turn = document.getElementById("turn");
const boardElement = document.getElementById("board");
const controls = document.getElementById("controls");
const message = document.getElementById("message");

// Connect to the kiosk's WebSocket server
const protocol = location.protocol === "https:" ? "wss:" : "ws:";

const socket = new WebSocket(
    `${protocol}//${location.host}/ws`
);

// Connection opened
socket.onopen = () => {
    connection.textContent = "Connected to kiosk";
};

// Connection closed
socket.onclose = () => {
    connection.textContent = "Disconnected";
};

// Connection error
socket.onerror = () => {
    connection.textContent = "Connection error";
};

// Receive messages from Python
socket.onmessage = (event) => {
    const data = JSON.parse(event.data);

    if (data.type === "game_state") {
        updateGame(data);
    }

    if (data.type === "message") {
        message.textContent = data.text;
    }
};

// Send messages to Python
function send(data) {
    if (socket.readyState === WebSocket.OPEN) {
        socket.send(JSON.stringify(data));
    }
}

// Update the board using information from Python
function updateGame(data) {
    boardElement.innerHTML = "";

    data.board.forEach((row) => {
        row.forEach((cell) => {
            const piece = document.createElement("div");

            piece.className = "cell";

            if (cell === 1) {
                piece.classList.add("player1");
            }

            if (cell === 2) {
                piece.classList.add("player2");
            }

            boardElement.appendChild(piece);
        });
    });

    turn.textContent = data.current_player === 1
        ? "Player 1's Turn"
        : "Player 2's Turn";
}

// Create seven column buttons
for (let column = 0; column < 7; column++) {
    const button = document.createElement("button");

    button.textContent = column + 1;

    button.onclick = () => {
        send({
            type: "drop",
            column: column
        });
    };

    controls.appendChild(button);
}