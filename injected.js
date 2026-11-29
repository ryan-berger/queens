let port = browser.runtime.connect({name: "queen-listener"});
console.log("injected.js")

port.onMessage.addListener((m) => {
    console.log(m);
    getGridCells()
});

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function getGridCells() {
    const items = document.querySelectorAll('div[data-cell-idx]');

    const n = Math.sqrt(items.length);
    if (n % 1 !== 0) {
        console.log("not square board, aborting");
        return;
    }

    console.log(items);

    let grid = [];

    let id = 0;
    let ids = new Map();

    for (let i = 0; i < n; i++) {
        let row = [];
        for (let j = 0; j < n; j++) {
            const idx = (i * n) + j;

            const color = window.getComputedStyle(items[idx]).backgroundColor;
            if (!ids.has(color)) {
                ids.set(color, id);
                id++;
            }

            const num = ids.get(color);
            row.push(num);
        }
        grid.push(row);
    }


    console.log("waiting on solve", grid)
    let response = await fetch("http://localhost:8000/solve/",
        {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({grid: grid}),
        },
    );

    if (!response.ok) {
        console.log(await response.text());
        return;
    }

    const solution = await response.json();
    if (solution.length !== n) {
        console.log("solution length does not match board size");
        return;
    }

    for (let i = 0; i < solution.length; i++) {
        for (let j = 0; j < n; j++) {
            const idx = (i * n) + j;
            if (solution[i][j] != 1) {
                continue;
            }

            for (let clicks = 0; clicks < 2; clicks++) {
                let mouseDown = new Event('mousedown', {cancelable: false, bubbles: true});
                let mouseUp = new Event('mouseup', {cancelable: false, bubbles: true});

                items[idx].dispatchEvent(mouseDown);
                items[idx].dispatchEvent(mouseUp);
                await delay(20);
            }
        }
    }

    return items;
}
