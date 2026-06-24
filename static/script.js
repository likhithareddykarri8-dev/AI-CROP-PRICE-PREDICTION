// script.js
// ----------------------------------------------------------
// This file:
//   1. Reads the form when user clicks Predict
//   2. Sends data to Flask /predict endpoint
//   3. Shows the returned results on screen
//   4. Calls /voice endpoint to play Telugu audio
// ----------------------------------------------------------

// Store last result globally so the voice button can use it
let lastResult = null;

async function predict() {
  // 1. Read all input values from the form
  const payload = {
    crop:          document.getElementById('crop').value,
    month:         document.getElementById('month').value,
    season:        document.getElementById('season').value,
    rainfall:      document.getElementById('rainfall').value,
    current_price: document.getElementById('current_price').value,
    quantity:      document.getElementById('quantity').value,
    cost:          document.getElementById('cost').value,
  };

  // 2. Send to Flask as JSON (POST request)
  const resp = await fetch('/predict', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });

  // 3. Parse the JSON response
  const data = await resp.json();
  lastResult = { ...data, crop: payload.crop };

  // 4. Fill in the result fields
  document.getElementById('r-price').textContent =
    '₹' + data.predicted_price.toLocaleString('en-IN') + ' / quintal';

  document.getElementById('r-suggestion').textContent = data.suggestion;
  document.getElementById('r-suggestion').style.color =
    data.suggestion === 'SELL NOW' ? '#c0392b' : '#1a5c2a';

  document.getElementById('r-reason').textContent = data.reason;

  document.getElementById('r-revenue').textContent =
    '₹' + data.revenue.toLocaleString('en-IN');

  document.getElementById('r-cost').textContent =
    '₹' + data.total_cost.toLocaleString('en-IN');

  const profitEl = document.getElementById('r-profit');
  profitEl.textContent = '₹' + data.profit.toLocaleString('en-IN');
  profitEl.className = data.profit >= 0 ? 'profit-pos' : 'profit-neg';

  // 5. Show the result card
  document.getElementById('result-box').style.display = 'block';
}

async function speak() {
  if (!lastResult) return;

  // Build a short Telugu summary sentence
  const text =
    `${lastResult.crop} పంట అంచనా ధర ` +
    `${lastResult.predicted_price} రూపాయలు. ` +
    `సలహా: ${lastResult.suggestion === 'SELL NOW' ? 'ఇప్పుడు అమ్మండి' : 'నిల్వ చేయండి'}. ` +
    `లాభం ${lastResult.profit} రూపాయలు.`;

  // Send text to Flask /voice endpoint
  const resp = await fetch('/voice', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text })
  });

  const data = await resp.json();

  // Play the returned base64 audio
  const player = document.getElementById('player');
  player.src = 'data:audio/mp3;base64,' + data.audio;
  player.play();
}
