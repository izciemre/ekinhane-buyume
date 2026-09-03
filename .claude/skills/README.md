# Skills

Bu klasördeki skill'ler, ekran görüntülerinde ve mesajda geçen araçların araştırılıp bu projeye
uyarlanmış hâlidir. Claude Code bu depoda çalışırken `.claude/skills/` altındaki skill'leri
otomatik olarak görür; ayrıca isimleriyle de çağrılabilirler.

Her SKILL.md, kaynağın yöntemini özetler ve bu projeye (ASP.NET MVC 5, .NET Framework 4.7.2,
Razor, Bootstrap 5) göre somutlaştırır. Hiçbiri üçüncü parti bir depoyu kopyalamaz; kaynaklar
aşağıda linklidir.

## Tasarım

| Skill | Ne yapar | Kaynak |
|---|---|---|
| `frontend-design` | Şablon gibi durmayan görsel yön: estetik karar, tipografi, palet, hareket, metin | [anthropics/skills · frontend-design](https://github.com/anthropics/skills/tree/main/skills/frontend-design) |
| `web-design-guidelines` | UI kodunu Web Interface Guidelines'a karşı denetler (`file:line` raporu) | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills/tree/main/skills/web-design-guidelines) · [vercel-labs/web-interface-guidelines](https://github.com/vercel-labs/web-interface-guidelines) |
| `taste` | Bir sitenin tasarım DNA'sını çıkarır: token'lar + neden öyle yapıldığı | [senlindesign/taste-skill](https://github.com/senlindesign/taste-skill) |
| `design-md` | Tek dosyalık tasarım sistemi sözleşmesi (`DESIGN.md`) yazar veya uygular | [VoltAgent/awesome-design-md](https://github.com/VoltAgent/awesome-design-md) · [VoltAgent/awesome-claude-design](https://github.com/VoltAgent/awesome-claude-design) |
| `image-to-code` | Ekran görüntüsü/mockup'tan kod üretir ve sonucu görüntüyle karşılaştırarak doğrular | ekran görüntüsü→kod skill ekosistemi |

## Tarayıcı ve doğrulama

| Skill | Ne yapar | Kaynak |
|---|---|---|
| `playwright-cli` | Gerçek tarayıcıyı shell'den sürer: gezinme, tıklama, screenshot, konsol/ağ | [`@playwright/cli`](https://www.npmjs.com/package/@playwright/cli) |

## İnceleme

| Skill | Ne yapar | Kaynak |
|---|---|---|
| `code-review` | Dört açıdan bağımsız inceleme, 0-100 güven skoru, sadece 80+ raporlanır | [anthropics/claude-code · plugins/code-review](https://github.com/anthropics/claude-code/tree/main/plugins/code-review) |
| `security-review` | Injection, authn/authz, sır sızıntısı, kripto, XSS, konfigürasyon + MVC'ye özel kontroller | [anthropics/claude-code-security-review](https://github.com/anthropics/claude-code-security-review) |
| `virtual-eng-team` | Ürün → mimari → tasarım → kod → QA → güvenlik → release rol geçişleri | [garrytan/gstack](https://github.com/garrytan/gstack) |

## Çalışma disiplini

| Skill | Ne yapar | Kaynak |
|---|---|---|
| `superpowers-workflow` | Beyin fırtınası → plan → TDD (RED-GREEN-REFACTOR) → ara inceleme → dal kapanışı | [obra/superpowers](https://github.com/obra/superpowers) |
| `agent-harness` | Önce araştır, bağlamı dar tut, öğrenilen kuralları kaydet, riskli işlemi kapıya bağla | [affaan-m/ECC](https://github.com/affaan-m/ECC) |
| `project-memory` | Oturumlar arası kalıcı bilgi: `CLAUDE.md`, karar kayıtları, devir notu | [thedotmack/claude-mem](https://github.com/thedotmack/claude-mem) |

## Tipik zincirler

- **Yeni bir sayfa tasarlamak:** `taste <referans-url>` → `design-md` → `frontend-design` →
  `web-design-guidelines` → `playwright-cli` ile ekran görüntüsü kontrolü.
- **Elimdeki mockup'ı koda dökmek:** `image-to-code` → `playwright-cli` (karşılaştırma) →
  `web-design-guidelines`.
- **Değişikliği göndermeden önce:** `code-review` → `security-review`; risk yüksekse
  `virtual-eng-team`.
- **Büyük bir işe başlarken:** `superpowers-workflow`, `agent-harness` disipliniyle birlikte.

## Orijinal araçları doğrudan kurmak isterseniz

Bu skill'ler yöntemi bu depoya taşır; araçların kendisini kurmak isterseniz:

```bash
# Playwright CLI
npm install -g @playwright/cli@latest && playwright-cli install --skills

# Superpowers (Claude Code plugin)
/plugin marketplace add obra/superpowers-marketplace
/plugin install superpowers@superpowers-marketplace

# ECC
npx ecc-universal setup

# Anthropic'in resmi skill'leri
git clone https://github.com/anthropics/skills
```

Marketplace kurulumları global (`~/.claude`) çalışır ve bu depodaki skill'lerle çakışmaz;
aynı isimde iki skill kurmaktan kaçının.
