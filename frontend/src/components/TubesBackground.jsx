import { useEffect, useRef } from "react";
import "./TubesBackground.css";

const randomColors = (n) =>
  Array.from({ length: n }, () =>
    "#" + Math.floor(Math.random() * 16777215).toString(16).padStart(6, "0")
  );

export default function TubesBackground({ children, quiet = false }) {
  const canvasRef = useRef(null);
  const tubesRef = useRef(null);

  useEffect(() => {
    // Skip the heavy WebGL effect for people who prefer reduced motion
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    let mounted = true;
    (async () => {
      try {
        // @vite-ignore stops Vite from trying to bundle this CDN URL
        const mod = await import(
          /* @vite-ignore */ "https://cdn.jsdelivr.net/npm/threejs-components@0.0.19/build/cursors/tubes1.min.js"
        );
        if (!mounted || !canvasRef.current) return;
        tubesRef.current = mod.default(canvasRef.current, {
          tubes: {
            colors: ["#f967fb", "#53bc28", "#6958d5"],
            lights: { intensity: 200, colors: ["#83f36e", "#fe8a2e", "#ff008a", "#60aed5"] },
          },
        });
      } catch (err) {
        console.error("Tubes background failed to load:", err);
      }
    })();
    return () => { mounted = false; };
  }, []);

  // Click on empty background randomizes colors
  const handleCanvasClick = () => {
    if (!tubesRef.current) return;
    tubesRef.current.tubes.setColors(randomColors(3));
    tubesRef.current.tubes.setLightsColors(randomColors(4));
  };

  return (
    <div className={`tubes${quiet ? " tubes--quiet" : ""}`}>
      <canvas ref={canvasRef} className="tubes__canvas" onClick={handleCanvasClick} />
      <div className="tubes__content">{children}</div>
    </div>
  );
}
