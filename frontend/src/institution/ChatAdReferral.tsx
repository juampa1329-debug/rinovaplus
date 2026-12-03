export type AdReferral = {
  headline?: string;
  body?: string;
  source_url?: string;
  image_url?: string;
};

function allowed(raw: string | undefined, image = false) {
  if (!raw) return undefined;
  try {
    const url = new URL(raw);
    if (
      url.protocol !== "https:" ||
      url.username ||
      url.password ||
      (url.port && url.port !== "443")
    )
      return undefined;
    const host = url.hostname;
    return (
      image
        ? host.endsWith(".fbcdn.net") || host.endsWith(".cdninstagram.com")
        : [
            "facebook.com",
            "www.facebook.com",
            "fb.me",
            "instagram.com",
            "www.instagram.com",
          ].includes(host)
    )
      ? raw
      : undefined;
  } catch {
    return undefined;
  }
}

export function ChatAdReferral({ value }: { value: AdReferral }) {
  const image = allowed(value.image_url, true);
  const source = allowed(value.source_url);
  return (
    <aside
      className="inbox-quoted-message inbox-ad-referral"
      aria-label="Anuncio de origen"
    >
      <small>Anuncio</small>
      {image && (
        <img
          src={image}
          alt="Vista previa del anuncio"
          loading="lazy"
          referrerPolicy="no-referrer"
          style={{
            maxWidth: "100%",
            width: 260,
            maxHeight: 160,
            objectFit: "cover",
            borderRadius: 8,
          }}
        />
      )}
      {value.headline && <strong>{value.headline}</strong>}
      {value.body && <span>{value.body}</span>}
      {source && (
        <a href={source} target="_blank" rel="noopener noreferrer">
          Ver anuncio
        </a>
      )}
    </aside>
  );
}
