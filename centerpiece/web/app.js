(() => {
  const SVG_NS = 'http://www.w3.org/2000/svg';
  const PIECE_PATHS = {
    K: '<path d="M22.5 11.63V6M20 8h5" fill="none" stroke-linecap="round"/><path d="M22.5 25s4.5-7.5 3-10.5c0 0-1-2.5-3-2.5s-3 2.5-3 2.5c-1.5 3 3 10.5 3 10.5" stroke-linecap="butt"/><path d="M11.5 37c5.5 3.5 15.5 3.5 21 0v-7s9-4.5 6-10.5c-4-6.5-13.5-3.5-16 4V27v-3.5c-3.5-7.5-13-10.5-16-4-3 6 5 10 5 10V37z"/><path d="M11.5 30c5.5-3 15.5-3 21 0M11.5 33.5c5.5-3 15.5-3 21 0M11.5 37c5.5-3 15.5-3 21 0" fill="none"/>',
    Q: '<circle cx="6" cy="12" r="2.2"/><circle cx="14" cy="9" r="2.2"/><circle cx="22.5" cy="8" r="2.2"/><circle cx="31" cy="9" r="2.2"/><circle cx="39" cy="12" r="2.2"/><path d="M9 26c8.5-1.5 21-1.5 27 0l2.5-12.5L31 25l-.3-14.1-5.2 13.6-3-14.5-3 14.5-5.2-13.6L14 25 6.5 13.5 9 26z"/><path d="M9 26c0 2 1.5 2 2.5 4 1 1.5 1 1 .5 3.5-1.5 1-1.5 2.5-1.5 2.5-1.5 1.5.5 2.5.5 2.5 6.5 1 16.5 1 23 0 0 0 1.5-1 0-2.5 0 0 .5-1.5-1-2.5-.5-2.5-.5-2 .5-3.5 1-2 2.5-2 2.5-4-8.5-1.5-18.5-1.5-27 0z"/><path d="M11.5 30c3.5-1 18.5-1 22 0M12 33.5c6-1 15-1 21 0" fill="none"/>',
    R: '<path d="M9 39h27v-3H9v3zM12 36v-4h21v4H12zM11 14V9h4v2h5V9h5v2h5V9h4v5"/><path d="M34 14l-3 3H14l-3-3"/><path d="M31 17v12.5H14V17"/><path d="M31 29.5l1.5 2.5h-20l1.5-2.5"/><path d="M11 14h23" fill="none"/>',
    B: '<path d="M9 36c3.39-.97 10.11.43 13.5-2 3.39 2.43 10.11 1.03 13.5 2 0 0 1.65.54 3 2-.68.97-1.65.99-3 .5-3.39-.97-10.11.46-13.5-1-3.39 1.46-10.11.03-13.5 1-1.35.49-2.32.47-3-.5 1.35-1.46 3-2 3-2z"/><path d="M15 32c2.5 2.5 12.5 2.5 15 0 .5-1.5 0-2 0-2 0-2.5-2.5-4-2.5-4 5.5-1.5 6-11.5-5-15.5-11 4-10.5 14-5 15.5 0 0-2.5 1.5-2.5 4 0 0-.5.5 0 2z"/><circle cx="22.5" cy="8" r="2.5"/><path d="M17.5 26h10M15 30h15M22.5 15.5v5M20 18h5" fill="none"/>',
    N: '<path d="M22 10c10.5 1 16.5 8 16 29H15c0-9 10-6.5 8-21"/><path d="M24 18c.38 2.91-5.55 7.37-8 9-3 2-2.82 4.34-5 4-1.042-.94 1.41-3.04 0-3-1 0 .19 1.23-1 2-1 0-4.003 1-4-4 0-2 6-12 6-12s1.89-1.9 2-3.5c-.73-.994-.5-2-.5-3 1-1 3 2.5 3 2.5h2s.78-1.992 2.5-3c1 0 1 3 1 3"/><circle cx="15" cy="15.5" r="1.2" class="pc-eye"/>',
    P: '<path d="M22.5 9c-2.21 0-4 1.79-4 4 0 .89.29 1.71.78 2.38C17.33 16.5 16 18.59 16 21c0 2.03.94 3.84 2.41 5.03-3 1.06-7.41 5.55-7.41 13.47h23c0-7.92-4.41-12.41-7.41-13.47 1.47-1.19 2.41-3 2.41-5.03 0-2.41-1.33-4.5-3.28-5.62.49-.67.78-1.49.78-2.38 0-2.21-1.79-4-4-4z"/>',
  };
  const CROWN_SVG = '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M3 18h18v-2H3v2zm0-3l2-9 5 4 2-6 2 6 5-4 2 9H3z"/></svg>';
  const MATE_SVG = '<svg viewBox="0 0 24 24" fill="currentColor"><g transform="rotate(40 12 12)"><path d="M11 4h2v2h2v2h-2v2.2c2.2.5 3.8 2.4 3.8 4.8H7.2c0-2.4 1.6-4.3 3.8-4.8V8H9V6h2V4zM6 17h12v2H6v-2z"/></g></svg>';

  const START_FEN = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';
  const SOUNDS = {
    move: new Audio('/audio/move.mp3'),
    capture: new Audio('/audio/capture.mp3'),
    notify: new Audio('/audio/notify.mp3'),
  };
  let muted = false;

  const playSound = (san) => {
    if (muted || !san) return;
    const play = (k, d = 0) => setTimeout(() => { try { const n = SOUNDS[k].cloneNode(); n.volume = 0.7; n.play().catch(() => {}); } catch {} }, d);
    if (san.includes('#')) { play('capture'); play('notify', 90); }
    else if (san.includes('x')) play('capture');
    else if (san.startsWith('O-O')) { play('move'); play('move', 95); }
    else play('move');
  };

  const $ = (id) => document.getElementById(id);
  const squaresEl = $('squares'), piecesEl = $('pieces'), arrowLine = $('arrow-line');
  const evalBar = $('eval-bar'), evalFill = $('eval-fill'), evalNum = $('eval-num');
  const statusEl = $('game-status'), latencyEl = $('latency-info'), movesEl = $('moves');
  const simsSel = $('sims-select'), sideSel = $('side-select');
  const topName = $('top-name'), botName = $('bot-name'), topDot = $('top-dot'), botDot = $('bot-dot'), topRes = $('top-res'), botRes = $('bot-res');

  const cells = [];
  for (let i = 0; i < 64; i++) {
    const c = document.createElement('div');
    c.className = 'sq ' + (((Math.floor(i / 8) + (i % 8)) % 2 === 0) ? 'light' : 'dark');
    c.dataset.disp = String(i);
    squaresEl.appendChild(c);
    cells.push(c);
  }

  let history = []; // [{ fen, san, from, to, cp }]
  let fen = START_FEN;
  let legalMoves = [];
  let selectedSq = -1;
  let humanSide = 'w';
  let flipped = false;
  let thinking = false;
  let gameOver = false;
  let result = null;
  let lastFrom = -1, lastTo = -1, lastCp = 20;

  const sqToIdx = (sq) => (8 - parseInt(sq[1], 10)) * 8 + (sq.charCodeAt(0) - 97);
  const idxToSq = (idx) => String.fromCharCode(97 + (idx % 8)) + String(8 - Math.floor(idx / 8));

  function fenToBoard(f) {
    const arr = Array(64).fill('');
    let idx = 0;
    for (const ch of f.split(' ')[0]) {
      if (ch === '/') continue;
      if (ch >= '1' && ch <= '8') idx += parseInt(ch, 10);
      else arr[idx++] = ch;
    }
    return arr;
  }

  function makePieceNode(ch, col, row) {
    const wrap = document.createElement('div');
    wrap.className = 'pnode';
    wrap.style.setProperty('--px', (col * 100) + '%');
    wrap.style.setProperty('--py', (row * 100) + '%');
    const svg = document.createElementNS(SVG_NS, 'svg');
    svg.setAttribute('viewBox', '0 0 45 45');
    svg.setAttribute('class', 'piece ' + (ch === ch.toUpperCase() ? 'w' : 'b'));
    svg.innerHTML = PIECE_PATHS[ch.toUpperCase()];
    wrap.appendChild(svg);
    return wrap;
  }

  function render() {
    const board = fenToBoard(fen);
    const files = 'abcdefgh';
    const targets = new Map();
    if (selectedSq >= 0) {
      const fromStr = idxToSq(selectedSq);
      for (const m of legalMoves) {
        if (m.uci.startsWith(fromStr)) targets.set(sqToIdx(m.uci.slice(2, 4)), m);
      }
    }

    for (let disp = 0; disp < 64; disp++) {
      const sq = flipped ? (63 - disp) : disp;
      const cell = cells[disp];
      cell.classList.toggle('hl', sq === lastFrom || sq === lastTo);
      cell.classList.toggle('sel', sq === selectedSq);
      cell.classList.toggle('legal', targets.has(sq) && !board[sq]);
      cell.classList.toggle('legal-cap', targets.has(sq) && Boolean(board[sq]));
      cell.innerHTML = '';
      const dr = Math.floor(disp / 8), df = disp % 8;
      if (df === 0) { const s = document.createElement('span'); s.className = 'coord rank'; s.textContent = String(flipped ? dr + 1 : 8 - dr); cell.appendChild(s); }
      if (dr === 7) { const s = document.createElement('span'); s.className = 'coord file'; s.textContent = files[flipped ? 7 - df : df]; cell.appendChild(s); }
    }

    piecesEl.innerHTML = '';
    const isMate = gameOver && (result === '1-0' || result === '0-1');
    const winK = result === '1-0' ? 'K' : 'k';
    const loseK = result === '1-0' ? 'k' : 'K';

    for (let sq = 0; sq < 64; sq++) {
      const ch = board[sq];
      if (!ch) continue;
      const disp = flipped ? (63 - sq) : sq;
      const node = makePieceNode(ch, disp % 8, Math.floor(disp / 8));
      if (isMate && ch === loseK) {
        node.classList.add('is-checkmated');
        const b = document.createElement('span'); b.className = 'kbadge lose'; b.innerHTML = MATE_SVG; node.appendChild(b);
      } else if (isMate && ch === winK) {
        node.classList.add('is-winner');
        const b = document.createElement('span'); b.className = 'kbadge win'; b.innerHTML = CROWN_SVG; node.appendChild(b);
      }
      piecesEl.appendChild(node);
    }

    if (lastFrom >= 0 && lastTo >= 0) {
      const d1 = flipped ? 63 - lastFrom : lastFrom, d2 = flipped ? 63 - lastTo : lastTo;
      const x1 = (d1 % 8) * 100 + 50, y1 = Math.floor(d1 / 8) * 100 + 50;
      const x2 = (d2 % 8) * 100 + 50, y2 = Math.floor(d2 / 8) * 100 + 50;
      const dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy) || 1;
      arrowLine.setAttribute('x1', String(x1)); arrowLine.setAttribute('y1', String(y1));
      arrowLine.setAttribute('x2', String(x2 - (dx / len) * 22)); arrowLine.setAttribute('y2', String(y2 - (dy / len) * 22));
      arrowLine.classList.add('on');
    } else { arrowLine.classList.remove('on'); }

    // Eval bar
    const pct = Math.max(5, Math.min(95, (1 / (1 + Math.exp(-lastCp / 260))) * 100));
    evalFill.style.setProperty('--ep', pct.toFixed(1) + '%');
    evalBar.classList.toggle('is-flipped', flipped);
    evalNum.textContent = (lastCp >= 0 ? '+' : '') + (lastCp / 100).toFixed(1);

    // Player headers
    const topIsWhite = flipped;
    topName.textContent = (topIsWhite === (humanSide === 'w')) ? 'You' : 'Geocentric Centerpiece V5';
    botName.textContent = (!topIsWhite === (humanSide === 'w')) ? 'You' : 'Geocentric Centerpiece V5';
    topDot.className = 'pdot ' + (topIsWhite ? 'w' : 'b');
    botDot.className = 'pdot ' + (topIsWhite ? 'b' : 'w');
    const [wR, bR] = result === '1-0' ? ['1', '0'] : result === '0-1' ? ['0', '1'] : result === '1/2-1/2' ? ['½', '½'] : ['', ''];
    topRes.textContent = topIsWhite ? wR : bR;
    botRes.textContent = topIsWhite ? bR : wR;

    // Move list
    movesEl.innerHTML = '';
    for (let i = 0; i < history.length; i += 2) {
      const row = document.createElement('div'); row.className = 'mrow';
      row.innerHTML = `<span class="mnum">${i / 2 + 1}.</span><span class="mv ${i === history.length - 1 ? 'cur' : ''}">${history[i].san}</span><span class="mv ${i + 1 === history.length - 1 ? 'cur' : ''}">${history[i + 1]?.san || ''}</span>`;
      movesEl.appendChild(row);
    }
    movesEl.scrollTop = movesEl.scrollHeight;
  }

  async function refreshLegal() {
    const r = await fetch('/v1/legal', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ fen }) }).then((x) => x.json());
    legalMoves = r.legal_moves || [];
    gameOver = Boolean(r.game_over);
    result = r.result;
    if (gameOver) statusEl.textContent = `Game over (${result})`;
    else statusEl.textContent = r.turn === humanSide ? `Your turn (${humanSide === 'w' ? 'White' : 'Black'})` : 'Centerpiece V5 is thinking…';
    render();
    return r;
  }

  async function applyUciAndNext(uci, san) {
    // Ask server for next FEN by using a lightweight local move or /v1/move?
    // For human moves we push via /v1/legal after computing FEN? Wait: let's ask server /v1/move directly for engine,
    // and for human move let's send move to /v1/legal? Let's just let /v1/move accept optional human_uci OR compute FEN!
    // Even cleaner: we send { fen } to /v1/move after updating FEN via server! Let's check:
    // Actually we can pass move to /v1/legal? Let's keep server simple — wait, let's check server.py!
  }

  // Wait: let's use a tiny client-side FEN updater for human moves OR call /v1/legal with `push`!
  // We'll add 2-line `push` support in server.py so python-chess validates & returns exact FEN + SAN!
  async function pushHumanMove(moveObj) {
    if (thinking || gameOver) return;
    selectedSq = -1;
    const r = await fetch('/v1/legal', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ fen, push: moveObj.uci }),
    }).then((x) => x.json());
    fen = r.fen;
    lastFrom = sqToIdx(moveObj.uci.slice(0, 2));
    lastTo = sqToIdx(moveObj.uci.slice(2, 4));
    history.push({ fen, san: moveObj.san, from: lastFrom, to: lastTo, cp: lastCp });
    playSound(moveObj.san);
    legalMoves = r.legal_moves || [];
    gameOver = Boolean(r.game_over);
    result = r.result;
    render();
    if (!gameOver) await engineTurn();
    else statusEl.textContent = `Game over (${result})`;
  }

  async function engineTurn() {
    if (gameOver) return;
    thinking = true;
    statusEl.textContent = 'Centerpiece V5 is thinking…';
    const sims = Number(simsSel.value);
    const r = await fetch('/v1/move', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ fen, sims }),
    }).then((x) => x.json());
    thinking = false;
    if (r.best_move) {
      fen = r.fen_after;
      lastFrom = sqToIdx(r.best_move.slice(0, 2));
      lastTo = sqToIdx(r.best_move.slice(2, 4));
      lastCp = r.cp_white ?? lastCp;
      history.push({ fen, san: r.best_san, from: lastFrom, to: lastTo, cp: lastCp });
      latencyEl.textContent = `${r.best_san} · ${r.latency_ms} ms (${r.sims} evals)`;
      playSound(r.best_san);
    }
    await refreshLegal();
  }

  squaresEl.addEventListener('click', (e) => {
    if (thinking || gameOver) return;
    const cell = e.target.closest('.sq');
    if (!cell) return;
    const disp = Number(cell.dataset.disp);
    const sq = flipped ? 63 - disp : disp;
    const board = fenToBoard(fen);

    if (selectedSq >= 0) {
      const fromStr = idxToSq(selectedSq), toStr = idxToSq(sq);
      const match = legalMoves.find((m) => m.uci === fromStr + toStr + 'q') || legalMoves.find((m) => m.uci === fromStr + toStr);
      if (match) { pushHumanMove(match); return; }
    }
    const piece = board[sq];
    const isMine = piece && ((humanSide === 'w') === (piece === piece.toUpperCase()));
    selectedSq = isMine ? sq : -1;
    render();
  });

  async function startNewGame() {
    thinking = false; selectedSq = -1; history = []; fen = START_FEN;
    lastFrom = -1; lastTo = -1; lastCp = 20; gameOver = false; result = null;
    humanSide = sideSel.value;
    flipped = (humanSide === 'b');
    latencyEl.textContent = 'Ready';
    await refreshLegal();
    if (humanSide === 'b') await engineTurn();
  }

  $('btn-new').addEventListener('click', startNewGame);
  sideSel.addEventListener('change', startNewGame);
  $('btn-flip').addEventListener('click', () => { flipped = !flipped; render(); });
  $('btn-mute').addEventListener('click', () => { muted = !muted; $('btn-mute').textContent = muted ? 'Sound: Off' : 'Sound: On'; });
  $('btn-copy-fen').addEventListener('click', () => { navigator.clipboard?.writeText(fen); $('btn-copy-fen').textContent = 'Copied'; setTimeout(() => { $('btn-copy-fen').textContent = 'Copy FEN'; }, 1400); });
  $('btn-undo').addEventListener('click', async () => {
    if (thinking || history.length === 0) return;
    const popCount = history.length >= 2 ? 2 : 1;
    for (let i = 0; i < popCount; i++) history.pop();
    const prev = history[history.length - 1];
    fen = prev ? prev.fen : START_FEN;
    lastFrom = prev ? prev.from : -1;
    lastTo = prev ? prev.to : -1;
    lastCp = prev ? prev.cp : 20;
    selectedSq = -1;
    await refreshLegal();
  });

  fetch('/v1/health').then((r) => r.json()).then((d) => {
    $('device-badge').textContent = `${d.device} · ${(d.params / 1e6).toFixed(0)}M params`;
  }).catch(() => {});

  startNewGame();
})();
