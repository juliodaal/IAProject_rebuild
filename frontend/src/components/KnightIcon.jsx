// Chess knight silhouette (single-path SVG, colored via currentColor).
export default function KnightIcon({ size = 26 }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 45 45"
      fill="currentColor"
      aria-hidden="true"
      focusable="false"
    >
      <path d="M22.5 9c-1.5 0-2.7.5-3.5 1.5-.5-.5-1.2-1-2-1-.4 0-1 .1-1.5.5.2.6.4 1.1.5 1.5-2.5 1.6-5.8 4.7-6.5 10-.6 4.5 1 6.5 1 6.5s1.5-2 2.5-2.5c-.3 1.5-.3 3 0 4.5 0 0-3.2 2.2-4.5 5.5-1.1 2.8-1 5.5-1 5.5h29s.4-6.8-3-11c-2.6-3.2-6.6-4-8.5-8.5-.7-1.7-.5-4-.5-4s2.4 1.7 3.5 3.5c.4.7.8 2.3.8 2.3l2.7-1.3s-.4-2.7-1.5-4.5C27.8 13.7 25.5 9 22.5 9zm-8 8.5a1.2 1.2 0 1 1 0 2.4 1.2 1.2 0 0 1 0-2.4z" />
    </svg>
  )
}
