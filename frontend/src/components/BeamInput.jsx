import { useRef } from "react";
import "./BeamInput.css";

// Controlled input with a beam that travels along the bottom edge on focus
export default function BeamInput({
  value,
  onChange,
  onSubmit,
  placeholder = "Search…",
  disabled = false,
  trailing, // e.g. a "Process" or send button
  className = "",
  ariaLabel,
}) {
  const inputRef = useRef(null);

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && value.trim()) onSubmit?.(value);
    if (e.key === "Escape") onChange("");
  };

  return (
    // .interactive because the content layer above the WebGL background has pointer-events: none
    <div className={`beam interactive ${className}`}>
      <label className="beam__field">
        <input
          ref={inputRef}
          type="text"
          value={value}
          placeholder={placeholder}
          disabled={disabled}
          aria-label={ariaLabel}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={handleKeyDown}
          className="beam__input"
        />
        {value && !disabled && (
          <button
            type="button"
            aria-label="Clear"
            className="beam__clear"
            onMouseDown={(e) => e.preventDefault()} // keep focus on the input
            onClick={() => { onChange(""); inputRef.current?.focus(); }}
          >
            ×
          </button>
        )}
        {trailing}
      </label>
      <span className="beam__line" aria-hidden="true" />
    </div>
  );
}
