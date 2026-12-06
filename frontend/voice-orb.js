// Drives the voice orb from live audio levels (mic = green, customer = violet).
const VoiceOrb = (() => {
  const orb = document.getElementById("orb");
  const label = document.getElementById("orbState");
  let micAn = null, custAn = null, raf = 0, buf = null, smooth = 0;

  function level(an) {
    if (!an) return 0;
    if (!buf || buf.length !== an.fftSize) buf = new Uint8Array(an.fftSize);
    an.getByteTimeDomainData(buf);
    let sum = 0;
    for (let i = 0; i < buf.length; i++) { const v = (buf[i] - 128) / 128; sum += v * v; }
    return Math.min(1, Math.sqrt(sum / buf.length) * 5);
  }

  function frame() {
    const m = level(micAn), c = level(custAn);
    const speaking = c > 0.04 && c >= m;
    const listening = !speaking && m > 0.05;
    const target = speaking ? c : listening ? m : 0;
    smooth += (target - smooth) * 0.35;
    orb.style.setProperty("--lvl", smooth.toFixed(3));
    orb.classList.toggle("speak", speaking);
    orb.classList.toggle("listen", listening);
    if (running) {
      const assist = document.getElementById("voiceMode").value === "assist";
      label.textContent = speaking ? (assist ? "Copilot is speaking" : "Customer is speaking") : listening ? "Listening to you" : (assist ? "Ask a product question" : "Your turn, pitch the product");
    }
    raf = requestAnimationFrame(frame);
  }

  let running = false;
  return {
    start(micAnalyser, customerAnalyser) {
      micAn = micAnalyser; custAn = customerAnalyser; running = true;
      orb.classList.remove("off");
      cancelAnimationFrame(raf); frame();
    },
    setCustomerAnalyser(an) { custAn = an; },
    stop(text) {
      running = false; cancelAnimationFrame(raf);
      micAn = custAn = null; smooth = 0;
      orb.style.setProperty("--lvl", 0);
      orb.classList.remove("speak", "listen"); orb.classList.add("off");
      label.textContent = text || "Ready when you are";
    },
    setLabel(t) { label.textContent = t; },
  };
})();
