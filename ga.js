/* GA4 da conta AceleraGO (criado em 08/12/2026). Só mede no domínio de
   produção, para preview e teste local não sujarem os dados. Todo clique em
   link de WhatsApp vira o evento whatsapp_click, com a página e o texto do
   botão: assim o GA4 mostra quais páginas levam a conversa. */
(function () {
  var ID = "G-MK4X0XCQ5G";
  if (!/(^|\.)acelerago\.com\.br$/.test(location.hostname)) return;
  var s = document.createElement("script");
  s.async = true;
  s.src = "https://www.googletagmanager.com/gtag/js?id=" + ID;
  document.head.appendChild(s);
  window.dataLayer = window.dataLayer || [];
  window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
  window.gtag("js", new Date());
  window.gtag("config", ID);
  document.addEventListener("click", function (e) {
    var a = e.target && e.target.closest && e.target.closest('a[href*="wa.me"], a[href*="api.whatsapp.com"]');
    if (!a) return;
    window.gtag("event", "whatsapp_click", {
      pagina: location.pathname,
      botao: (a.textContent || "").trim().slice(0, 80),
      transport_type: "beacon",
    });
  }, true);
})();
