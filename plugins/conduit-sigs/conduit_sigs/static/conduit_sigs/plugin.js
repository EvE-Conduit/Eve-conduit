import { Alert as e, Avatar as t, Badge as n, Button as r, Card as i, CardBody as a, CardHeader as o, ConfirmDialog as s, Dialog as c, DiscordPings as l, EmptyState as u, Field as d, Input as f, PageHeader as p, SearchInput as m, Segmented as h, Select as g, Skeleton as _, Switch as v, THead as y, Table as b, Td as x, Textarea as S, Th as C, Tr as w, api as T, cn as E, date as D, definePlugin as ee, num as O, timeAgo as k, toast as A, useCurrentUser as te } from "@conduit/sdk";
import { useMutation as j, useQuery as M, useQueryClient as N } from "@tanstack/react-query";
import { Link as P, useNavigate as ne, useParams as F } from "react-router";
import { Fragment as re, useEffect as ie, useState as I } from "react";
import { Fragment as L, jsx as R, jsxs as z } from "react/jsx-runtime";
//#region src/icons.tsx
function B({ children: e, className: t = "size-4" }) {
	return /* @__PURE__ */ R("svg", {
		viewBox: "0 0 24 24",
		fill: "none",
		stroke: "currentColor",
		strokeWidth: 2,
		strokeLinecap: "round",
		strokeLinejoin: "round",
		className: t,
		"aria-hidden": !0,
		children: e
	});
}
var V = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [
		/* @__PURE__ */ R("path", { d: "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" }),
		/* @__PURE__ */ R("circle", {
			cx: "9",
			cy: "7",
			r: "4"
		}),
		/* @__PURE__ */ R("path", { d: "M22 21v-2a4 4 0 0 0-3-3.87" }),
		/* @__PURE__ */ R("path", { d: "M16 3.13a4 4 0 0 1 0 7.75" })
	]
}), ae = (e) => /* @__PURE__ */ R(B, {
	...e,
	children: /* @__PURE__ */ R("path", { d: "M20 6 9 17l-5-5" })
}), H = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [/* @__PURE__ */ R("path", { d: "M18 6 6 18" }), /* @__PURE__ */ R("path", { d: "m6 6 12 12" })]
}), oe = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [/* @__PURE__ */ R("rect", {
		width: "18",
		height: "11",
		x: "3",
		y: "11",
		rx: "2",
		ry: "2"
	}), /* @__PURE__ */ R("path", { d: "M7 11V7a5 5 0 0 1 10 0v4" })]
}), se = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [/* @__PURE__ */ R("path", { d: "M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.496.496 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z" }), /* @__PURE__ */ R("path", { d: "m21.854 2.147-10.94 10.939" })]
}), ce = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [
		/* @__PURE__ */ R("path", { d: "M18 11V6a2 2 0 0 0-4 0v5" }),
		/* @__PURE__ */ R("path", { d: "M14 10V4a2 2 0 0 0-4 0v6" }),
		/* @__PURE__ */ R("path", { d: "M10 10.5V6a2 2 0 0 0-4 0v8" }),
		/* @__PURE__ */ R("path", { d: "M18 8a2 2 0 1 1 4 0v6a8 8 0 0 1-8 8h-2c-2.8 0-4.5-.86-5.99-2.34l-3.6-3.6a2 2 0 0 1 2.83-2.82L7 15" })
	]
}), le = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [
		/* @__PURE__ */ R("path", { d: "M15 3h6v6" }),
		/* @__PURE__ */ R("path", { d: "M10 14 21 3" }),
		/* @__PURE__ */ R("path", { d: "M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" })
	]
}), ue = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [/* @__PURE__ */ R("path", { d: "M5 12h14" }), /* @__PURE__ */ R("path", { d: "M12 5v14" })]
}), de = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [
		/* @__PURE__ */ R("path", { d: "M3 6h18" }),
		/* @__PURE__ */ R("path", { d: "M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6" }),
		/* @__PURE__ */ R("path", { d: "M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2" })
	]
}), fe = (e) => /* @__PURE__ */ R(B, {
	...e,
	children: /* @__PURE__ */ R("path", { d: "m18 15-6-6-6 6" })
}), pe = (e) => /* @__PURE__ */ R(B, {
	...e,
	children: /* @__PURE__ */ R("path", { d: "m6 9 6 6 6-6" })
}), me = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [/* @__PURE__ */ R("path", { d: "m12 19-7-7 7-7" }), /* @__PURE__ */ R("path", { d: "M19 12H5" })]
}), he = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [/* @__PURE__ */ R("path", { d: "M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z" }), /* @__PURE__ */ R("circle", {
		cx: "12",
		cy: "12",
		r: "3"
	})]
}), U = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [/* @__PURE__ */ R("path", { d: "M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z" }), /* @__PURE__ */ R("path", { d: "m9 12 2 2 4-4" })]
}), ge = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [/* @__PURE__ */ R("rect", {
		width: "14",
		height: "14",
		x: "8",
		y: "8",
		rx: "2",
		ry: "2"
	}), /* @__PURE__ */ R("path", { d: "M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2" })]
}), _e = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [/* @__PURE__ */ R("path", { d: "M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z" }), /* @__PURE__ */ R("line", {
		x1: "4",
		x2: "4",
		y1: "22",
		y2: "15"
	})]
}), ve = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [
		/* @__PURE__ */ R("path", { d: "M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8" }),
		/* @__PURE__ */ R("path", { d: "M21 3v5h-5" }),
		/* @__PURE__ */ R("path", { d: "M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16" }),
		/* @__PURE__ */ R("path", { d: "M8 16H3v5" })
	]
}), ye = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [/* @__PURE__ */ R("path", { d: "M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0" }), /* @__PURE__ */ R("circle", {
		cx: "12",
		cy: "12",
		r: "3"
	})]
}), be = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [
		/* @__PURE__ */ R("path", { d: "m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3" }),
		/* @__PURE__ */ R("path", { d: "M12 9v4" }),
		/* @__PURE__ */ R("path", { d: "M12 17h.01" })
	]
}), xe = /(!\[[^\]\n]{0,200}\]\([^)\s]{1,2000}\)|\[\[[^\]\n]{1,300}\]\]|\*\*[^*\n]{1,500}\*\*|\*[^*\s][^*\n]{0,500}\*|_[^_\s][^_\n]{0,500}_|~~[^~\n]{1,500}~~|`[^`\n]{1,500}`|\[[^\]\n]{1,200}\]\([^)\s]{1,2000}\))/g;
function Se(e) {
	return e.normalize("NFKD").replace(/[^\x00-\x7f]/g, "").toLowerCase().replace(/[^\w\s-]/g, "").replace(/[-\s]+/g, "-").replace(/^[-_]+|[-_]+$/g, "");
}
function Ce(e) {
	return e.startsWith("https://") || e.startsWith("/") && !e.startsWith("//") && !e.includes("\\") || e.startsWith("#") ? e : null;
}
function we(e) {
	try {
		return new URL(e).origin === window.location.origin;
	} catch {
		return !1;
	}
}
function Te(e) {
	return e.replace(/!\[([^\]\n]{0,200})\]\([^)\s]{1,2000}\)/g, "$1").replace(/\[\[([^\]|\n]{1,200})(?:\|([^\]\n]{1,200}))?\]\]/g, (e, t, n) => n ?? t).replace(/\[([^\]\n]{1,200})\]\([^)\s]{1,2000}\)/g, "$1").replace(/[*_`~]+/g, "").trim();
}
function W(e, t, n) {
	let r = [], i = 0, a = 0;
	for (let o of e.matchAll(xe)) {
		let s = o[0], c = o.index ?? 0;
		c > i && r.push(e.slice(i, c));
		let l = `${t}-${a++}`;
		if (s.startsWith("![")) {
			let [, e, t] = s.match(/^!\[([^\]]*)\]\(([^)\s]+)\)$/) ?? [], n = t && t.startsWith("https://") ? t : null;
			n && !we(n) ? r.push(/* @__PURE__ */ R("a", {
				href: n,
				target: "_blank",
				rel: "noreferrer",
				className: "text-accent-ink underline underline-offset-4 hover:no-underline",
				children: e || "Image"
			}, l)) : r.push(n ? /* @__PURE__ */ R("img", {
				src: n,
				alt: e ?? "",
				loading: "lazy",
				referrerPolicy: "no-referrer",
				className: "my-2 max-h-[480px] max-w-full border border-border"
			}, l) : e);
		} else if (s.startsWith("[[")) {
			let [, e, t] = s.match(/^\[\[([^\]|]+)(?:\|([^\]]+))?\]\]$/) ?? [], i = e ? Se(e.trim()) : "";
			r.push(i ? /* @__PURE__ */ R(P, {
				to: `${n.linkBase}/${i}`,
				className: "text-accent-ink underline underline-offset-4 decoration-accent/40 hover:no-underline",
				children: (t ?? e ?? "").trim()
			}, l) : s);
		} else if (s.startsWith("**")) r.push(/* @__PURE__ */ R("strong", {
			className: "font-semibold text-text",
			children: W(s.slice(2, -2), l, n)
		}, l));
		else if (s.startsWith("~~")) r.push(/* @__PURE__ */ R("s", {
			className: "text-subtle",
			children: W(s.slice(2, -2), l, n)
		}, l));
		else if (s.startsWith("`")) r.push(/* @__PURE__ */ R("code", {
			className: "bg-hover px-1 py-0.5 font-mono text-[0.9em] text-text",
			children: s.slice(1, -1)
		}, l));
		else if (s.startsWith("[")) {
			let [, e, t] = s.match(/^\[([^\]]+)\]\(([^)\s]+)\)$/) ?? [], n = t ? Ce(t) : null;
			r.push(n ? /* @__PURE__ */ R("a", {
				href: n,
				className: "text-accent-ink underline underline-offset-4 hover:no-underline",
				...n.startsWith("https://") ? {
					target: "_blank",
					rel: "noreferrer"
				} : {},
				children: e
			}, l) : e);
		} else r.push(/* @__PURE__ */ R("em", { children: W(s.slice(1, -1), l, n) }, l));
		i = c + s.length;
	}
	return i < e.length && r.push(e.slice(i)), r;
}
function G(e, t, n) {
	return e.split("\n").map((e, r) => /* @__PURE__ */ z(re, { children: [r > 0 && /* @__PURE__ */ R("br", {}), W(e, `${t}-l${r}`, n)] }, `${t}-l${r}`));
}
var K = /^(\s*)([-*]|\d+[.)])\s+(.*)$/, Ee = /^\[([ xX])\]\s+(.*)$/;
function De(e) {
	let t = {
		text: "",
		ordered: !1,
		children: []
	}, n = [{
		indent: -1,
		item: t
	}];
	for (let t of e) {
		let e = t.match(K);
		if (!e) {
			let e = n[n.length - 1].item;
			e.text += `\n${t.trim()}`;
			continue;
		}
		let r = e[1].replace(/\t/g, "  ").length, i = {
			text: e[3],
			ordered: /\d/.test(e[2]),
			children: []
		};
		for (; n.length > 1 && n[n.length - 1].indent >= r;) n.pop();
		n[n.length - 1].item.children.push(i), n.push({
			indent: r,
			item: i
		});
	}
	return t.children;
}
function Oe(e, t, n) {
	let r = e[0]?.ordered;
	return /* @__PURE__ */ R(r ? "ol" : "ul", {
		className: `${r ? "list-decimal" : "list-disc"} space-y-1 pl-5`,
		children: e.map((e, r) => {
			let i = e.text.match(Ee);
			return /* @__PURE__ */ z("li", {
				className: i ? "list-none -ml-5 flex items-start gap-2" : void 0,
				children: [i ? /* @__PURE__ */ z(L, { children: [/* @__PURE__ */ R("input", {
					type: "checkbox",
					checked: i[1] !== " ",
					readOnly: !0,
					tabIndex: -1,
					className: "mt-1 size-3.5 shrink-0 accent-[var(--site-accent)]",
					"aria-label": i[1] === " " ? "Not done" : "Done"
				}), /* @__PURE__ */ R("span", { children: G(i[2], `${t}-${r}`, n) })] }) : G(e.text, `${t}-${r}`, n), e.children.length > 0 && /* @__PURE__ */ R("div", {
					className: "mt-1",
					children: Oe(e.children, `${t}-${r}-c`, n)
				})]
			}, r);
		})
	}, t);
}
function q(e) {
	return e.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((e) => e.trim());
}
function ke(e, t, n) {
	let [r, , ...i] = e, a = q(e[1]).map((e) => e.startsWith(":") && e.endsWith(":") ? "center" : e.endsWith(":") ? "right" : "left"), o = (e) => a[e] === "center" ? "text-center" : a[e] === "right" ? "text-right" : "text-left";
	return /* @__PURE__ */ R("div", {
		className: "overflow-x-auto border border-border",
		children: /* @__PURE__ */ z("table", {
			className: "w-full text-sm",
			children: [/* @__PURE__ */ R("thead", {
				className: "bg-surface-2",
				children: /* @__PURE__ */ R("tr", { children: q(r).map((e, r) => /* @__PURE__ */ R("th", {
					className: `px-3 py-2 text-xs font-semibold uppercase tracking-[0.1em] text-muted ${o(r)}`,
					children: W(e, `${t}-h${r}`, n)
				}, r)) })
			}), /* @__PURE__ */ R("tbody", {
				className: "divide-y divide-border",
				children: i.map((e, r) => /* @__PURE__ */ R("tr", { children: q(e).map((e, i) => /* @__PURE__ */ R("td", {
					className: `px-3 py-2 align-top ${o(i)}`,
					children: W(e, `${t}-r${r}c${i}`, n)
				}, i)) }, r))
			})]
		})
	}, t);
}
var Ae = {
	1: "text-2xl font-semibold",
	2: "text-xl font-semibold mt-8 first:mt-0",
	3: "text-base font-semibold mt-6 first:mt-0",
	4: "text-sm font-semibold uppercase tracking-[0.12em] mt-4 first:mt-0"
};
function je({ text: e, ctx: t }) {
	let n = e.replace(/\r\n/g, "\n").split("\n"), r = [], i = 0, a = 0, o = () => `b${a++}`;
	for (; i < n.length;) {
		let e = n[i];
		if (!e.trim()) {
			i++;
			continue;
		}
		let a = e.match(/^\s*```\s*(\w*)\s*$/);
		if (a) {
			let e = [];
			for (i++; i < n.length && !/^\s*```\s*$/.test(n[i]);) e.push(n[i++]);
			i++, r.push(/* @__PURE__ */ R("pre", {
				className: "overflow-x-auto border border-border bg-surface-2 p-3 font-mono text-[13px] leading-relaxed text-text",
				"data-lang": a[1] || void 0,
				children: /* @__PURE__ */ R("code", { children: e.join("\n") })
			}, o()));
			continue;
		}
		let s = e.match(/^(#{1,4})\s+(.+?)\s*#*\s*$/);
		if (s) {
			let e = s[1].length, n = Se(Te(s[2])) || "section", a = t.ids.get(n) ?? 0;
			t.ids.set(n, a + 1), a && (n = `${n}-${a + 1}`);
			let c = `h${Math.min(e + 1, 6)}`;
			r.push(/* @__PURE__ */ R(c, {
				id: n,
				className: `group scroll-mt-24 text-text ${Ae[e]}`,
				children: /* @__PURE__ */ R("a", {
					href: `#${n}`,
					className: "no-underline",
					children: W(s[2], `h${n}`, t)
				})
			}, o())), i++;
			continue;
		}
		if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(e)) {
			r.push(/* @__PURE__ */ R("hr", { className: "border-border" }, o())), i++;
			continue;
		}
		if (e.trim().startsWith("|") && i + 1 < n.length && /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/.test(n[i + 1])) {
			let a = [e, n[i + 1]];
			for (i += 2; i < n.length && n[i].trim().startsWith("|");) a.push(n[i++]);
			r.push(ke(a, o(), t));
			continue;
		}
		if (e.startsWith(">")) {
			let e = [];
			for (; i < n.length && n[i].startsWith(">");) e.push(n[i++].replace(/^>\s?/, ""));
			r.push(/* @__PURE__ */ R("blockquote", {
				className: "border-l-2 border-accent/50 pl-4 text-muted",
				children: /* @__PURE__ */ R(je, {
					text: e.join("\n"),
					ctx: t
				})
			}, o()));
			continue;
		}
		if (K.test(e)) {
			let e = [];
			for (; i < n.length && n[i].trim() && (K.test(n[i]) || /^\s{2,}/.test(n[i]));) e.push(n[i++]);
			r.push(Oe(De(e), o(), t));
			continue;
		}
		let c = [];
		for (; i < n.length && n[i].trim() && !/^(#{1,4}\s|\s*```|>|\s*\|)/.test(n[i]) && !K.test(n[i]);) c.push(n[i++]);
		c.length === 0 && (c.push(e), i++), r.push(/* @__PURE__ */ R("p", { children: G(c.join("\n"), o(), t) }, o()));
	}
	return /* @__PURE__ */ R(L, { children: r });
}
function Me({ text: e, linkBase: t, className: n = "" }) {
	let r = {
		linkBase: t,
		ids: /* @__PURE__ */ new Map()
	};
	return /* @__PURE__ */ R("div", {
		className: `space-y-4 text-[15px] leading-relaxed text-muted [&_p]:text-muted ${n}`,
		children: /* @__PURE__ */ R(je, {
			text: e,
			ctx: r
		})
	});
}
//#endregion
//#region src/types.ts
var Ne = {
	open: {
		label: "Open",
		tone: "info"
	},
	checks: {
		label: "Checks running",
		tone: "info"
	},
	voting: {
		label: "In review",
		tone: "accent"
	},
	approved: {
		label: "Approved",
		tone: "success"
	},
	rejected: {
		label: "Not approved",
		tone: "danger"
	},
	withdrawn: {
		label: "Withdrawn",
		tone: "neutral"
	},
	expired: {
		label: "Ended",
		tone: "warning"
	}
}, Pe = {
	left_coalition: "left the coalition",
	revet_expired: "re-vet not approved in time",
	withdrawn: "withdrawn"
}, J = "/api/p/sigs", Fe = "/api/public/p/sigs", Y = "/p/sigs";
//#endregion
//#region src/shared.tsx
function X({ status: e }) {
	return /* @__PURE__ */ R(n, {
		tone: Ne[e].tone,
		children: Ne[e].label
	});
}
function Z(e) {
	return Pe[e] ?? e;
}
function Ie({ q: e, value: t, onChange: n }) {
	let r;
	return r = e.kind === "long" ? /* @__PURE__ */ R(S, {
		rows: 4,
		value: t ?? "",
		onChange: (e) => n(e.target.value)
	}) : e.kind === "yesno" ? /* @__PURE__ */ R(h, {
		value: t === !0 ? "yes" : t === !1 ? "no" : "",
		onChange: (e) => n(e === "yes" || e !== "no" && null),
		options: [{
			value: "yes",
			label: "Yes"
		}, {
			value: "no",
			label: "No"
		}],
		"aria-label": e.label
	}) : e.kind === "choice" ? /* @__PURE__ */ z(g, {
		value: t ?? "",
		onChange: (e) => n(e.target.value),
		className: "max-w-xs",
		children: [/* @__PURE__ */ R("option", {
			value: "",
			children: "Choose…"
		}), e.choices.map((e) => /* @__PURE__ */ R("option", {
			value: e,
			children: e
		}, e))]
	}) : /* @__PURE__ */ R(f, {
		value: t ?? "",
		onChange: (e) => n(e.target.value)
	}), /* @__PURE__ */ z("div", {
		className: "space-y-1.5",
		children: [
			/* @__PURE__ */ z("span", {
				className: "block text-[13px] font-medium text-text",
				children: [e.label, e.required && /* @__PURE__ */ R("span", {
					className: "ml-0.5 text-danger-fg",
					children: "*"
				})]
			}),
			e.help && /* @__PURE__ */ R("p", {
				className: "text-xs text-muted",
				children: e.help
			}),
			/* @__PURE__ */ R("div", { children: r })
		]
	});
}
function Le({ value: e }) {
	return e === !0 ? /* @__PURE__ */ R("span", { children: "Yes" }) : e === !1 ? /* @__PURE__ */ R("span", { children: "No" }) : e == null || e === "" ? /* @__PURE__ */ R("span", {
		className: "text-subtle",
		children: "No answer"
	}) : /* @__PURE__ */ R("span", {
		className: "whitespace-pre-line",
		children: e
	});
}
function Re({ items: e }) {
	return e.length ? /* @__PURE__ */ R("ul", {
		className: "space-y-2 text-sm",
		children: e.map((e, t) => /* @__PURE__ */ z("li", {
			className: "flex items-start gap-2",
			children: [/* @__PURE__ */ R("span", {
				className: E("mt-0.5 shrink-0", e.ok ? "text-success-fg" : "text-danger-fg"),
				children: e.ok ? /* @__PURE__ */ R(ae, {}) : /* @__PURE__ */ R(H, {})
			}), /* @__PURE__ */ z("span", { children: [e.text, e.value && /* @__PURE__ */ R("span", {
				className: "block text-xs text-muted",
				children: e.value
			})] })]
		}, t))
	}) : /* @__PURE__ */ R("p", {
		className: "text-sm text-muted",
		children: "No requirements."
	});
}
var ze = {
	approved: "approved",
	rejected: "not approved",
	withdrawn: "withdrawn"
};
function Be({ messages: e, vetter: i, onSend: a, disabled: o }) {
	let [s, c] = I(""), [l, u] = I(i), [d, f] = I(!1), p = async () => {
		if (s.trim()) {
			f(!0);
			try {
				await a(s, l), c("");
			} catch (e) {
				A.error(e instanceof Error ? e.message : "Couldn't send");
			} finally {
				f(!1);
			}
		}
	};
	return /* @__PURE__ */ z("div", {
		className: "space-y-4",
		children: [e.length === 0 ? /* @__PURE__ */ R("p", {
			className: "text-sm text-muted",
			children: i ? "No notes or messages yet." : "No messages yet. The vetters may write to you here."
		}) : /* @__PURE__ */ R("ol", {
			className: "space-y-3",
			children: e.map((e) => e.event && ze[e.event] ? /* @__PURE__ */ z("li", {
				className: "flex items-center gap-2 text-xs text-muted",
				children: [
					/* @__PURE__ */ R("span", { className: "h-px flex-1 bg-border" }),
					/* @__PURE__ */ z("span", { children: [
						"Request ",
						ze[e.event],
						" · ",
						k(e.created_at)
					] }),
					/* @__PURE__ */ R("span", { className: "h-px flex-1 bg-border" })
				]
			}, e.id) : /* @__PURE__ */ z("li", {
				className: E("flex gap-3 border p-3", e.internal ? "border-warning/30 bg-warning-soft/60" : "border-border bg-surface-2/60"),
				children: [/* @__PURE__ */ R(t, {
					src: e.portrait,
					name: e.author,
					size: "sm"
				}), /* @__PURE__ */ z("div", {
					className: "min-w-0 flex-1",
					children: [/* @__PURE__ */ z("div", {
						className: "flex flex-wrap items-center gap-2 text-xs",
						children: [
							/* @__PURE__ */ R("span", {
								className: "font-medium text-text",
								children: e.author
							}),
							/* @__PURE__ */ R("span", {
								className: "text-subtle",
								children: k(e.created_at)
							}),
							e.internal && /* @__PURE__ */ z(n, {
								tone: "warning",
								children: [/* @__PURE__ */ R(oe, { className: "size-3" }), " vetters only"]
							})
						]
					}), /* @__PURE__ */ R("p", {
						className: "mt-1 whitespace-pre-line text-sm",
						children: e.text
					})]
				})]
			}, e.id))
		}), !o && /* @__PURE__ */ z("div", {
			className: "space-y-2",
			children: [/* @__PURE__ */ R(S, {
				rows: 3,
				value: s,
				onChange: (e) => c(e.target.value),
				placeholder: i ? l ? "A note for the other vetters…" : "A message to the candidate (they won't see your name)…" : "Write to the vetters…",
				onKeyDown: (e) => {
					e.key === "Enter" && (e.ctrlKey || e.metaKey) && p();
				}
			}), /* @__PURE__ */ z("div", {
				className: "flex flex-wrap items-center justify-between gap-3",
				children: [i ? /* @__PURE__ */ z("label", {
					className: "inline-flex items-center gap-2 text-sm text-muted",
					children: [/* @__PURE__ */ R(v, {
						checked: l,
						onCheckedChange: u
					}), l ? "Internal note: only vetters see it" : "Message: the candidate sees it, signed “Vetters”"]
				}) : /* @__PURE__ */ R("span", {
					className: "text-xs text-subtle",
					children: "Ctrl+Enter sends"
				}), /* @__PURE__ */ z(r, {
					variant: l ? "secondary" : "primary",
					loading: d,
					disabled: !s.trim(),
					onClick: p,
					children: [
						!d && R(l ? oe : se, {}),
						" ",
						l ? "Add note" : "Send"
					]
				})]
			})]
		})]
	});
}
//#endregion
//#region src/candidate.tsx
function Ve() {
	let { data: t, isLoading: n } = M({
		queryKey: ["sigs", "me"],
		queryFn: () => T.get(`${J}/me`)
	});
	if (n || !t) return /* @__PURE__ */ R(_, { className: "h-64" });
	let s = t.memberships.filter((e) => e.stage !== "ended"), c = t.requests.filter((e) => [
		"open",
		"checks",
		"voting"
	].includes(e.status)), l = s.length === 1 ? s[0].program.name : null;
	return /* @__PURE__ */ z(L, { children: [
		/* @__PURE__ */ R(p, {
			eyebrow: "SIGs",
			title: l ?? "Your SIGs",
			icon: /* @__PURE__ */ R(U, {}),
			description: "Special interest groups you're in or have asked to join. Each SIG has its own link to ask from.",
			actions: t.is_vetter ? /* @__PURE__ */ R(P, {
				to: `${Y}/queue`,
				children: /* @__PURE__ */ z(r, {
					variant: "primary",
					children: [/* @__PURE__ */ R(V, {}), " Vetting queue"]
				})
			}) : void 0
		}),
		/* @__PURE__ */ z("div", {
			className: "grid gap-6 xl:grid-cols-2",
			children: [
				/* @__PURE__ */ z(i, { children: [/* @__PURE__ */ R(o, { title: "Your SIGs" }), s.length === 0 ? /* @__PURE__ */ R(a, {
					className: "text-sm text-muted",
					children: "You aren't in a SIG yet. Ask a SIG for its link to request access."
				}) : /* @__PURE__ */ R("ul", {
					className: "divide-y divide-border",
					children: s.map((e) => /* @__PURE__ */ z("li", {
						className: "flex items-center justify-between gap-3 px-card py-3 text-sm",
						children: [/* @__PURE__ */ R("span", {
							className: "font-medium",
							children: e.program.name
						}), /* @__PURE__ */ R("span", {
							className: "text-xs text-muted",
							children: e.stage === "probation" ? `On probation until ${D(e.probation_until)}` : `Vetted since ${D(e.since)}`
						})]
					}, e.program.id))
				})] }),
				/* @__PURE__ */ z(i, { children: [/* @__PURE__ */ R(o, { title: "Your requests" }), t.requests.length === 0 ? /* @__PURE__ */ R(a, {
					className: "text-sm text-muted",
					children: "No requests yet."
				}) : /* @__PURE__ */ R("ul", {
					className: "divide-y divide-border",
					children: t.requests.map((e) => /* @__PURE__ */ R("li", { children: /* @__PURE__ */ z(P, {
						to: `${Y}/requests/${e.id}`,
						className: "flex items-center justify-between gap-3 px-card py-3 text-sm hover:bg-hover",
						children: [/* @__PURE__ */ z("span", { children: [e.program.name, e.kind === "revet" && /* @__PURE__ */ R("span", {
							className: "ml-2 text-xs text-muted",
							children: "re-vet"
						})] }), /* @__PURE__ */ z("span", {
							className: "flex items-center gap-3 text-xs text-muted",
							children: [
								D(e.created_at),
								" ",
								/* @__PURE__ */ R(X, { status: e.status })
							]
						})]
					}) }, e.id))
				})] }),
				t.vouchable.length > 0 && /* @__PURE__ */ R(He, { items: t.vouchable })
			]
		}),
		c.some((e) => e.kind === "revet") && /* @__PURE__ */ R(e, {
			tone: "info",
			title: "Time to be vetted again",
			className: "mt-6",
			children: "The vetters are looking at your account again. Nothing to do unless they write to you."
		})
	] });
}
function He({ items: e }) {
	let a = N(), [c, l] = I(null), [u, d] = I(""), f = j({
		mutationFn: () => T.post(`${J}/requests/${c.id}/vouch`, { note: u }),
		onSuccess: () => {
			A.success(`You vouched for ${c.user.name}. Only the vetters see it.`), l(null), d(""), a.invalidateQueries({ queryKey: ["sigs", "me"] });
		},
		onError: (e) => A.error(e.message)
	});
	return /* @__PURE__ */ z(i, { children: [
		/* @__PURE__ */ R(o, {
			title: "Vouch for someone",
			description: "People asking to join your SIGs. Vouch only for pilots you know; only the vetters see it."
		}),
		/* @__PURE__ */ R("ul", {
			className: "divide-y divide-border",
			children: e.map((e) => /* @__PURE__ */ z("li", {
				className: "flex items-center gap-3 px-card py-3 text-sm",
				children: [
					/* @__PURE__ */ R(t, {
						src: e.user.portrait,
						name: e.user.name,
						size: "sm"
					}),
					/* @__PURE__ */ z("span", {
						className: "flex-1",
						children: [/* @__PURE__ */ R("span", {
							className: "font-medium",
							children: e.user.name
						}), /* @__PURE__ */ R("span", {
							className: "block text-xs text-muted",
							children: e.program
						})]
					}),
					e.vouched ? /* @__PURE__ */ R(n, {
						tone: "success",
						children: "Vouched"
					}) : /* @__PURE__ */ z(r, {
						size: "sm",
						onClick: () => l(e),
						children: [/* @__PURE__ */ R(ce, {}), " Vouch"]
					})
				]
			}, e.id))
		}),
		/* @__PURE__ */ R(s, {
			open: !!c,
			onOpenChange: (e) => !e && l(null),
			title: `Vouch for ${c?.user.name}?`,
			confirmLabel: "Vouch",
			onConfirm: () => f.mutateAsync(),
			children: /* @__PURE__ */ R(S, {
				rows: 3,
				value: u,
				onChange: (e) => d(e.target.value),
				placeholder: "How do you know them? (for the vetters)"
			})
		})
	] });
}
function Ue() {
	let { slug: t } = F(), s = N(), c = [
		"sigs",
		"join",
		t
	], { data: l, isLoading: d, error: f } = M({
		queryKey: c,
		queryFn: () => T.get(`${J}/join/${t}`),
		retry: !1
	}), [m, h] = I({}), g = j({
		mutationFn: () => T.post(`${J}/join/${t}`, { answers: m }),
		onSuccess: () => {
			A.success("Request sent. The vetters have been told."), s.invalidateQueries({ queryKey: c }), s.invalidateQueries({ queryKey: ["sigs", "me"] });
		},
		onError: (e) => A.error(e.message)
	});
	if (f) return /* @__PURE__ */ R(u, {
		icon: /* @__PURE__ */ R(U, {}),
		title: "This SIG isn't taking requests",
		description: "The link may be old, or switched off. Ask the SIG for its current link."
	});
	if (d || !l) return /* @__PURE__ */ R(_, { className: "h-96" });
	let v = l.program;
	return /* @__PURE__ */ z(L, { children: [/* @__PURE__ */ R(p, {
		eyebrow: `SIG · run for the coalition, not recruitment into ${v.site}`,
		title: v.name,
		icon: /* @__PURE__ */ R(U, {})
	}), /* @__PURE__ */ z("div", {
		className: "grid gap-6 xl:grid-cols-[1fr_380px]",
		children: [/* @__PURE__ */ z("div", {
			className: "space-y-6",
			children: [
				v.description && /* @__PURE__ */ R(i, { children: /* @__PURE__ */ R(a, { children: /* @__PURE__ */ R(Me, {
					text: v.description,
					linkBase: "/p/sigs"
				}) }) }),
				l.state === "member" && /* @__PURE__ */ z(e, {
					tone: "success",
					title: "You're in",
					children: [l.membership.stage === "probation" ? `You're on probation until ${D(l.membership.probation_until)}, then fully vetted.` : `You've been vetted for ${v.name} since ${D(l.membership.since)}.`, l.discord_servers?.map((e) => /* @__PURE__ */ z("div", {
						className: "mt-3 flex flex-wrap items-center gap-2",
						children: [e.joined ? /* @__PURE__ */ R("a", {
							href: e.url,
							target: "_blank",
							rel: "noreferrer",
							children: /* @__PURE__ */ z(r, {
								size: "sm",
								children: [
									"Open ",
									e.name,
									" on Discord"
								]
							})
						}) : /* @__PURE__ */ R(P, {
							to: e.join_page,
							children: /* @__PURE__ */ z(r, {
								size: "sm",
								variant: "primary",
								children: [
									"Join the SIG server (",
									e.name,
									")"
								]
							})
						}), !e.joined && !e.linked && /* @__PURE__ */ R("span", {
							className: "text-xs text-muted",
							children: "Link your Discord account first; the Discord page walks you through it."
						})]
					}, e.id))]
				}),
				l.state === "requested" && /* @__PURE__ */ z(i, { children: [/* @__PURE__ */ R(o, {
					title: "Your request",
					actions: /* @__PURE__ */ R(X, { status: l.request.status })
				}), /* @__PURE__ */ z(a, {
					className: "space-y-3 text-sm",
					children: [/* @__PURE__ */ z("p", { children: [
						"Sent ",
						D(l.request.created_at),
						". The vetters are looking at it."
					] }), /* @__PURE__ */ R(P, {
						to: `/p/sigs/requests/${l.request.id}`,
						children: /* @__PURE__ */ R(r, { children: "Open your request" })
					})]
				})] }),
				l.state === "not_eligible" && /* @__PURE__ */ R(e, {
					tone: "warning",
					title: "You can't ask to join",
					children: l.reason
				}),
				l.state === "form" && /* @__PURE__ */ z(i, { children: [/* @__PURE__ */ R(o, { title: "Ask to join" }), /* @__PURE__ */ z(a, {
					className: "space-y-5",
					children: [
						!l.requirements_met && /* @__PURE__ */ R(e, {
							tone: "warning",
							title: "Not yet",
							children: "You can send this once you meet every requirement listed on the right."
						}),
						v.questions.map((e) => /* @__PURE__ */ R(Ie, {
							q: e,
							value: m[e.id],
							onChange: (t) => h({
								...m,
								[e.id]: t
							})
						}, e.id)),
						/* @__PURE__ */ R(e, {
							tone: "info",
							title: "What the vetters can see",
							children: /* @__PURE__ */ z("span", {
								className: "flex items-start gap-2",
								children: [/* @__PURE__ */ R(ye, { className: "mt-0.5 size-4 shrink-0" }), /* @__PURE__ */ z("span", { children: ["While your request is open, this SIG's vetters can open the character sheets of every character on your account (skills, assets, wallet and the rest your logins allow). It stops when the request is decided.", v.esi_scopes.length > 0 && /* @__PURE__ */ z(L, { children: [
									" The SIG asks your characters to have granted: ",
									/* @__PURE__ */ R("span", {
										className: "font-mono text-xs",
										children: v.esi_scopes.join(", ")
									}),
									"."
								] })] })]
							})
						}),
						/* @__PURE__ */ z(r, {
							variant: "primary",
							loading: g.isPending,
							disabled: !l.requirements_met,
							onClick: () => g.mutate(),
							children: [!g.isPending && /* @__PURE__ */ R(se, {}), " Send request"]
						})
					]
				})] })
			]
		}), /* @__PURE__ */ z("div", {
			className: "space-y-6",
			children: [l.checklist && l.checklist.length > 0 && /* @__PURE__ */ z(i, { children: [/* @__PURE__ */ R(o, { title: "Requirements" }), /* @__PURE__ */ z(a, {
				className: "space-y-3",
				children: [/* @__PURE__ */ R(Re, { items: l.checklist }), l.data_stale && /* @__PURE__ */ z("p", {
					className: "text-xs text-muted",
					children: [
						"Your synced skills are more than a day old. ",
						/* @__PURE__ */ R(P, {
							to: "/characters",
							className: "underline",
							children: "Refresh my characters"
						}),
						" and look again."
					]
				})]
			})] }), (v.alliances.length > 0 || v.corporations.length > 0) && /* @__PURE__ */ z(i, { children: [/* @__PURE__ */ R(o, { title: "Open to" }), /* @__PURE__ */ R(a, {
				className: "flex flex-wrap gap-1.5",
				children: [...v.alliances, ...v.corporations].map((e) => /* @__PURE__ */ z(n, { children: [e.name, e.ticker ? ` [${e.ticker}]` : ""] }, e.id))
			})] })]
		})]
	})] });
}
function We({ data: t, onChange: n }) {
	let c = [
		"open",
		"checks",
		"voting"
	].includes(t.status), [l, u] = I(!1), [d, f] = I(Object.fromEntries((t.questions ?? []).map((e) => [e.id, e.answer]))), m = j({
		mutationFn: () => T.put(`${J}/requests/${t.id}/answers`, { answers: d }),
		onSuccess: (e) => {
			n(e), A.success("Answers saved");
		},
		onError: (e) => A.error(e.message)
	});
	return /* @__PURE__ */ z(L, { children: [
		/* @__PURE__ */ R(P, {
			to: Y,
			className: "mb-4 inline-flex items-center gap-1.5 text-sm text-muted hover:text-text",
			children: "Your SIGs"
		}),
		/* @__PURE__ */ R(p, {
			eyebrow: t.kind === "revet" ? "Re-vet" : "Your request",
			title: t.program.name,
			icon: /* @__PURE__ */ R(U, {}),
			description: `Sent ${D(t.created_at)}${t.end_reason ? ` · ended: ${Z(t.end_reason)}` : ""}`,
			actions: /* @__PURE__ */ z("div", {
				className: "flex items-center gap-2",
				children: [/* @__PURE__ */ R(X, { status: t.status }), c && t.kind === "new" && /* @__PURE__ */ z(r, {
					variant: "ghost",
					onClick: () => u(!0),
					children: [/* @__PURE__ */ R(H, {}), " Withdraw"]
				})]
			})
		}),
		/* @__PURE__ */ z("div", {
			className: "grid gap-6 xl:grid-cols-[1fr_380px]",
			children: [/* @__PURE__ */ z("div", {
				className: "space-y-6",
				children: [c && /* @__PURE__ */ R(e, {
					tone: "info",
					title: "While this is open",
					children: "The SIG's vetters can open your characters' sheets. That stops when it's decided."
				}), /* @__PURE__ */ z(i, { children: [/* @__PURE__ */ R(o, {
					title: "Messages",
					description: "Between you and the vetters."
				}), /* @__PURE__ */ R(a, { children: /* @__PURE__ */ R(Be, {
					messages: t.messages ?? [],
					vetter: !1,
					disabled: !c,
					onSend: (e) => T.post(`${J}/requests/${t.id}/messages`, {
						text: e,
						internal: !1
					}).then(n)
				}) })] })]
			}), /* @__PURE__ */ z(i, { children: [/* @__PURE__ */ R(o, { title: "Your answers" }), /* @__PURE__ */ z(a, {
				className: "space-y-4 text-sm",
				children: [
					(t.questions ?? []).length === 0 && /* @__PURE__ */ R("p", {
						className: "text-muted",
						children: "No questions."
					}),
					c ? (t.questions ?? []).map((e) => /* @__PURE__ */ R(Ie, {
						q: e,
						value: d[e.id],
						onChange: (t) => f({
							...d,
							[e.id]: t
						})
					}, e.id)) : (t.questions ?? []).map((e) => /* @__PURE__ */ z("div", { children: [/* @__PURE__ */ R("div", {
						className: "text-xs font-medium uppercase tracking-wider text-subtle",
						children: e.label
					}), /* @__PURE__ */ R("div", {
						className: "mt-1",
						children: /* @__PURE__ */ R(Le, { value: e.answer })
					})] }, e.id)),
					c && (t.questions ?? []).length > 0 && /* @__PURE__ */ R(r, {
						loading: m.isPending,
						onClick: () => m.mutate(),
						children: "Save answers"
					})
				]
			})] })]
		}),
		/* @__PURE__ */ R(s, {
			open: l,
			onOpenChange: u,
			title: "Withdraw your request?",
			danger: !0,
			confirmLabel: "Withdraw",
			onConfirm: () => T.post(`${J}/requests/${t.id}/withdraw`).then(n)
		})
	] });
}
//#endregion
//#region src/requirements.tsx
function Ge(e) {
	return Object.fromEntries(e.params.map((e) => [e.name, e.default ?? (e.multiple ? [] : e.type === "bool" ? !1 : e.type === "choice" ? e.choices[0]?.value : "")]));
}
var Ke = /* @__PURE__ */ new Set([
	"skill",
	"corporation",
	"alliance",
	"ship",
	"ship_group",
	"item"
]);
function qe({ value: e, onChange: t }) {
	let { data: n = [] } = M({
		queryKey: ["sigs", "rule-types"],
		queryFn: () => T.get(`${J}/rule-types`),
		staleTime: 3e5
	}), i = e.rules ?? [], a = e.match ?? "all", o = (e, n = a) => t(e.length ? {
		match: n,
		rules: e
	} : {}), s = Object.fromEntries(n.map((e) => [e.key, e]));
	return /* @__PURE__ */ z("div", {
		className: "space-y-3",
		children: [
			i.length > 1 && /* @__PURE__ */ R(h, {
				value: a,
				onChange: (e) => o(i, e),
				options: [{
					value: "all",
					label: "Meet all"
				}, {
					value: "any",
					label: "Meet any"
				}],
				"aria-label": "Match"
			}),
			i.length === 0 && /* @__PURE__ */ R("p", {
				className: "text-sm text-subtle",
				children: "No requirements: anyone in the coalition may ask."
			}),
			i.map((e, t) => {
				let n = s[e.type];
				return /* @__PURE__ */ z("div", {
					className: "space-y-2 border border-border bg-surface-2/40 p-3",
					children: [
						/* @__PURE__ */ z("div", {
							className: "flex items-center gap-2",
							children: [
								/* @__PURE__ */ R("span", {
									className: "flex-1 text-sm font-medium",
									children: n?.label ?? e.type
								}),
								/* @__PURE__ */ z("label", {
									className: "inline-flex items-center gap-1.5 text-xs text-muted",
									children: [/* @__PURE__ */ R(v, {
										checked: !!e.negate,
										onCheckedChange: (e) => o(i.map((n, r) => r === t ? {
											...n,
											negate: e
										} : n))
									}), " Not"]
								}),
								/* @__PURE__ */ R(r, {
									size: "icon-sm",
									variant: "ghost",
									className: "text-danger-fg",
									onClick: () => o(i.filter((e, n) => n !== t)),
									"aria-label": "Remove requirement",
									children: /* @__PURE__ */ R(de, {})
								})
							]
						}),
						!n && /* @__PURE__ */ R("p", {
							className: "text-xs text-warning-fg",
							children: "Only someone who manages access can change this one."
						}),
						n?.params.map((n) => /* @__PURE__ */ R(Je, {
							spec: n,
							value: e.params[n.name],
							onChange: (e) => o(i.map((r, i) => i === t ? {
								...r,
								params: {
									...r.params,
									[n.name]: e
								}
							} : r))
						}, n.name))
					]
				}, t);
			}),
			/* @__PURE__ */ z(g, {
				value: "",
				onChange: (e) => {
					let t = s[e.target.value];
					t && o([...i, {
						type: t.key,
						params: Ge(t),
						negate: !1
					}]);
				},
				className: "max-w-sm",
				"aria-label": "Add a requirement",
				children: [/* @__PURE__ */ R("option", {
					value: "",
					children: "+ Add a requirement…"
				}), n.map((e) => /* @__PURE__ */ z("option", {
					value: e.key,
					children: [
						e.category,
						": ",
						e.label
					]
				}, e.key))]
			})
		]
	});
}
function Je({ spec: e, value: t, onChange: n }) {
	return e.type === "bool" ? /* @__PURE__ */ z("label", {
		className: "inline-flex items-center gap-2 text-xs",
		children: [
			/* @__PURE__ */ R(v, {
				checked: !!t,
				onCheckedChange: n
			}),
			" ",
			e.label
		]
	}) : e.type === "choice" ? /* @__PURE__ */ z("label", {
		className: "block text-xs text-muted",
		children: [e.label, /* @__PURE__ */ R(g, {
			value: String(t ?? ""),
			onChange: (e) => n(e.target.value),
			className: "mt-1 max-w-sm",
			children: e.choices.map((e) => /* @__PURE__ */ R("option", {
				value: e.value,
				children: e.label
			}, e.value))
		})]
	}) : Ke.has(e.type) ? /* @__PURE__ */ R(Ye, {
		spec: e,
		value: t,
		onChange: n
	}) : /* @__PURE__ */ z("label", {
		className: "block text-xs text-muted",
		children: [
			e.label,
			/* @__PURE__ */ R(f, {
				type: e.type === "int" ? "number" : "text",
				value: String(t ?? ""),
				min: e.min ?? void 0,
				max: e.max ?? void 0,
				onChange: (t) => n(e.type === "int" ? Number(t.target.value) : t.target.value),
				className: "mt-1 max-w-xs"
			}),
			e.help && /* @__PURE__ */ R("span", {
				className: "mt-1 block text-subtle",
				children: e.help
			})
		]
	});
}
function Ye({ spec: e, value: t, onChange: r }) {
	let i = (Array.isArray(t) ? t : t ? [t] : []).map(Number), [a, o] = I(""), { data: s = [] } = M({
		queryKey: [
			"sigs",
			"rule-options",
			e.type,
			i.join(",")
		],
		queryFn: () => T.get(`${J}/rule-options?type=${e.type}&ids=${i.join(",")}`),
		enabled: i.length > 0
	}), { data: c = [] } = M({
		queryKey: [
			"sigs",
			"rule-options",
			e.type,
			"q",
			a
		],
		queryFn: () => T.get(`${J}/rule-options?type=${e.type}&q=${encodeURIComponent(a)}`),
		enabled: a.trim().length >= 2
	}), l = (t) => {
		r(e.multiple ? [.../* @__PURE__ */ new Set([...i, t])] : t), o("");
	};
	return /* @__PURE__ */ z("div", {
		className: "space-y-1.5 text-xs text-muted",
		children: [
			/* @__PURE__ */ R("div", { children: e.label }),
			/* @__PURE__ */ R("div", {
				className: "flex flex-wrap gap-1.5",
				children: s.map((t) => /* @__PURE__ */ z(n, {
					tone: "accent",
					children: [t.name, /* @__PURE__ */ R("button", {
						type: "button",
						"aria-label": `Remove ${t.name}`,
						onClick: () => r(e.multiple ? i.filter((e) => e !== t.id) : null),
						children: /* @__PURE__ */ R(H, { className: "size-3" })
					})]
				}, t.id))
			}),
			(e.multiple || i.length === 0) && /* @__PURE__ */ R(f, {
				value: a,
				onChange: (e) => o(e.target.value),
				placeholder: "Search…",
				className: "max-w-sm"
			}),
			c.length > 0 && /* @__PURE__ */ R("ul", {
				className: "max-h-40 max-w-sm divide-y divide-border overflow-auto border border-border",
				children: c.map((e) => /* @__PURE__ */ R("li", { children: /* @__PURE__ */ z("button", {
					type: "button",
					className: "w-full px-2 py-1 text-left hover:bg-hover",
					onClick: () => l(e.id),
					children: [
						e.name,
						" ",
						/* @__PURE__ */ R("span", {
							className: "text-subtle",
							children: e.hint
						})
					]
				}) }, e.id))
			}),
			e.help && /* @__PURE__ */ R("span", {
				className: "block text-subtle",
				children: e.help
			})
		]
	});
}
//#endregion
//#region src/programs.tsx
var Xe = [
	{
		value: "text",
		label: "Short answer"
	},
	{
		value: "long",
		label: "Long answer"
	},
	{
		value: "yesno",
		label: "Yes / no"
	},
	{
		value: "choice",
		label: "Pick one"
	}
], Ze = {
	name: "",
	slug: "",
	description: "",
	open: !0,
	link_enabled: !0,
	invite_only: !1,
	esi_scopes: [],
	candidate_group: null,
	probation_group: null,
	vetted_group: null,
	vetter_group: null,
	approvals_needed: 2,
	veto: !0,
	vouches_allowed: !0,
	vouches_required: 0,
	probation_days: 0,
	revet_days: 0,
	revet_grace_days: 14,
	brake_percent: 25,
	requirements: {},
	show_requirements_public: !0,
	allowed_alliances: [],
	allowed_corporations: [],
	allowed_states: [],
	allowed_groups: [],
	questions: [{
		id: "",
		label: "Why do you want to join?",
		help: "",
		kind: "long",
		choices: [],
		required: !0
	}, {
		id: "",
		label: "Who in the SIG knows you?",
		help: "",
		kind: "text",
		choices: [],
		required: !1
	}]
};
function Qe(e) {
	return {
		...e,
		candidate_group: e.candidate_group?.id ?? null,
		probation_group: e.probation_group?.id ?? null,
		vetted_group: e.vetted_group?.id ?? null,
		vetter_group: e.vetter_group?.id ?? null,
		allowed_states: e.allowed_states.map((e) => e.id),
		allowed_groups: e.allowed_groups.map((e) => e.id),
		questions: e.questions.map((e) => ({ ...e }))
	};
}
var $e = (e) => `${window.location.origin}/public/p/sigs/${e}`;
function et() {
	let t = N(), { data: o, isLoading: c } = M({
		queryKey: ["sigs", "programs"],
		queryFn: () => T.get(`${J}/programs`)
	}), [d, m] = I(null), [h, g] = I(null), [y, b] = I(null), x = () => t.invalidateQueries({ queryKey: ["sigs"] }), S = (e) => A.error(e.message), C = j({
		mutationFn: (e) => {
			let t = {
				...e,
				allowed_alliances: e.allowed_alliances.map((e) => e.id),
				allowed_corporations: e.allowed_corporations.map((e) => e.id),
				questions: e.questions.map(({ choicesText: e, ...t }) => ({
					...t,
					choices: t.kind === "choice" ? (e ?? t.choices.join("\n")).split("\n") : []
				}))
			};
			return e.id ? T.put(`${J}/programs/${e.id}`, t) : T.post(`${J}/programs`, t);
		},
		onSuccess: () => {
			A.success("Program saved"), m(null), x();
		},
		onError: S
	}), w = j({
		mutationFn: ({ p: e, enabled: t, slug: n }) => T.put(`${J}/programs/${e.id}/link`, {
			enabled: t,
			slug: n
		}),
		onSuccess: () => {
			b(null), x();
		},
		onError: S
	}), E = j({
		mutationFn: (e) => T.post(`${J}/batches/${e}/confirm`),
		onSuccess: (e) => {
			A.success(`${e.removed} taken out`), x();
		},
		onError: S
	});
	return /* @__PURE__ */ z(L, { children: [
		/* @__PURE__ */ z(P, {
			to: Y,
			className: "mb-4 inline-flex items-center gap-1.5 text-sm text-muted hover:text-text",
			children: [/* @__PURE__ */ R(me, {}), " SIGs"]
		}),
		/* @__PURE__ */ R(p, {
			eyebrow: "SIGs",
			title: "Programs",
			icon: /* @__PURE__ */ R(he, {}),
			description: "One program per SIG: who may ask, who vets, how many approvals it takes, and which groups people move through.",
			actions: /* @__PURE__ */ z(r, {
				variant: "primary",
				onClick: () => m({
					...Ze,
					questions: Ze.questions.map((e) => ({ ...e }))
				}),
				children: [/* @__PURE__ */ R(ue, {}), " New program"]
			})
		}),
		c || !o ? /* @__PURE__ */ R(_, { className: "h-40" }) : o.programs.length === 0 ? /* @__PURE__ */ R(i, { children: /* @__PURE__ */ R(u, {
			icon: /* @__PURE__ */ R(he, {}),
			title: "No programs yet",
			description: "Make the groups first (Candidate, Vetted, optionally Probation, and the vetters), then a program."
		}) }) : /* @__PURE__ */ R("div", {
			className: "space-y-4",
			children: o.programs.map((t) => /* @__PURE__ */ R(i, { children: /* @__PURE__ */ z(a, {
				className: "space-y-3",
				children: [
					t.pending_batch && /* @__PURE__ */ z(e, {
						tone: "warning",
						title: `Safety brake: ${t.pending_batch.people.length} of ${t.pending_batch.population} people would be taken out at once`,
						action: /* @__PURE__ */ R(r, {
							size: "sm",
							variant: "solidDanger",
							loading: E.isPending,
							onClick: () => E.mutate(t.pending_batch.id),
							children: "Take them out"
						}),
						children: [
							"Their mains are no longer in the coalition: ",
							t.pending_batch.people.map((e) => `${e.name}${e.alliance ? ` (${e.alliance})` : ""}`).join(", "),
							". Confirm, or wait for the next check (it looks again every 30 minutes)."
						]
					}),
					/* @__PURE__ */ z("div", {
						className: "flex flex-wrap items-start justify-between gap-3",
						children: [/* @__PURE__ */ z("div", {
							className: "min-w-0",
							children: [/* @__PURE__ */ R("div", {
								className: "font-medium",
								children: t.name
							}), /* @__PURE__ */ z("div", {
								className: "mt-1 flex flex-wrap items-center gap-2 text-xs text-muted",
								children: [
									/* @__PURE__ */ z("span", {
										className: "font-mono",
										children: ["/public/p/sigs/", t.slug]
									}),
									/* @__PURE__ */ z(r, {
										size: "sm",
										variant: "ghost",
										onClick: () => navigator.clipboard.writeText($e(t.slug)).then(() => A.success("Link copied")),
										children: [/* @__PURE__ */ R(ge, {}), " Copy link"]
									}),
									/* @__PURE__ */ R(r, {
										size: "sm",
										variant: "ghost",
										onClick: () => b({
											p: t,
											slug: t.slug
										}),
										children: "Change"
									})
								]
							})]
						}), /* @__PURE__ */ z("label", {
							className: "inline-flex shrink-0 items-center gap-2 text-xs text-muted",
							children: [t.link_enabled ? "Link on" : "Link off", /* @__PURE__ */ R(v, {
								checked: t.link_enabled,
								onCheckedChange: (e) => w.mutate({
									p: t,
									enabled: e
								}),
								"aria-label": `${t.name}'s link is on`
							})]
						})]
					}),
					/* @__PURE__ */ z("div", {
						className: "flex flex-wrap gap-1.5",
						children: [
							/* @__PURE__ */ z(n, { children: [t.members, " in it"] }),
							/* @__PURE__ */ z(n, { children: [
								t.open_requests,
								" open request",
								t.open_requests === 1 ? "" : "s"
							] }),
							/* @__PURE__ */ z(n, { children: [
								t.approvals_needed,
								" approvals",
								t.veto ? ", veto" : ""
							] }),
							t.invite_only && /* @__PURE__ */ R(n, {
								tone: "warning",
								children: "invite only"
							}),
							t.candidate_group && /* @__PURE__ */ R(n, {
								tone: "accent",
								children: t.candidate_group.name
							}),
							t.probation_group && /* @__PURE__ */ z(n, {
								tone: "accent",
								children: [
									t.probation_group.name,
									" · ",
									t.probation_days,
									"d"
								]
							}),
							t.vetted_group && /* @__PURE__ */ R(n, {
								tone: "accent",
								children: t.vetted_group.name
							}),
							t.vetter_group && /* @__PURE__ */ z(n, { children: ["vetters: ", t.vetter_group.name] })
						]
					}),
					t.requirements_text && /* @__PURE__ */ z("p", {
						className: "text-xs text-muted",
						children: ["Requirements: ", t.requirements_text]
					}),
					/* @__PURE__ */ z("div", {
						className: "flex gap-2",
						children: [/* @__PURE__ */ R(r, {
							size: "sm",
							onClick: () => m(Qe(t)),
							children: "Edit"
						}), !t.requests && /* @__PURE__ */ z(r, {
							size: "sm",
							variant: "ghost",
							className: "text-danger-fg",
							onClick: () => g(t),
							children: [/* @__PURE__ */ R(de, {}), " Delete"]
						})]
					})
				]
			}) }, t.id))
		}),
		/* @__PURE__ */ R("div", {
			className: "mt-6 max-w-3xl",
			children: /* @__PURE__ */ R(l, { plugin: "sigs" })
		}),
		d && o && /* @__PURE__ */ R(rt, {
			draft: d,
			setDraft: m,
			data: o,
			saving: C.isPending,
			onSave: () => C.mutate(d)
		}),
		/* @__PURE__ */ R(s, {
			open: !!h,
			onOpenChange: (e) => !e && g(null),
			title: `Delete ${h?.name}?`,
			danger: !0,
			confirmLabel: "Delete",
			onConfirm: () => T.delete(`${J}/programs/${h.id}`).then(x)
		}),
		/* @__PURE__ */ R(s, {
			open: !!y,
			onOpenChange: (e) => !e && b(null),
			title: "Change the link",
			description: "The old link stops working straight away.",
			confirmLabel: "Change",
			onConfirm: () => w.mutateAsync({
				p: y.p,
				slug: y.slug
			}),
			children: /* @__PURE__ */ R(f, {
				value: y?.slug ?? "",
				onChange: (e) => y && b({
					...y,
					slug: e.target.value.toLowerCase()
				}),
				className: "font-mono"
			})
		})
	] });
}
function Q({ label: e, value: t, onChange: n, groups: r, hint: i, optional: a }) {
	return /* @__PURE__ */ R(d, {
		label: e,
		hint: i,
		required: !a,
		children: /* @__PURE__ */ z(g, {
			value: t ?? "",
			onChange: (e) => n(e.target.value ? Number(e.target.value) : null),
			children: [/* @__PURE__ */ R("option", {
				value: "",
				children: a ? "None" : "Choose…"
			}), r.map((e) => /* @__PURE__ */ R("option", {
				value: e.id,
				children: e.name
			}, e.id))]
		})
	});
}
function tt({ all: e, value: t, onChange: n }) {
	return /* @__PURE__ */ R("div", {
		className: "flex flex-wrap gap-2",
		children: e.map((e) => {
			let r = t.includes(e.id);
			return /* @__PURE__ */ R("button", {
				type: "button",
				"aria-pressed": r,
				onClick: () => n(r ? t.filter((t) => t !== e.id) : [...t, e.id]),
				className: `border px-3 py-1.5 text-sm transition-colors ${r ? "border-accent bg-accent-soft text-text" : "border-border text-muted hover:border-accent/60"}`,
				children: e.name
			}, e.id);
		})
	});
}
function nt({ alliances: e, corporations: t, onChange: r }) {
	let [i, a] = I(""), { data: o = [] } = M({
		queryKey: [
			"sigs",
			"entities",
			i
		],
		queryFn: () => T.get(`${J}/entities?q=${encodeURIComponent(i)}`),
		enabled: i.trim().length >= 2
	});
	return /* @__PURE__ */ z("div", {
		className: "space-y-2",
		children: [
			/* @__PURE__ */ z("div", {
				className: "flex flex-wrap gap-1.5",
				children: [
					e.map((i) => /* @__PURE__ */ z(n, {
						tone: "accent",
						children: [
							i.name,
							" ",
							/* @__PURE__ */ R("button", {
								type: "button",
								onClick: () => r(e.filter((e) => e.id !== i.id), t),
								"aria-label": `Remove ${i.name}`,
								children: /* @__PURE__ */ R(H, { className: "size-3" })
							})
						]
					}, `a${i.id}`)),
					t.map((i) => /* @__PURE__ */ z(n, { children: [
						i.name,
						" ",
						/* @__PURE__ */ R("button", {
							type: "button",
							onClick: () => r(e, t.filter((e) => e.id !== i.id)),
							"aria-label": `Remove ${i.name}`,
							children: /* @__PURE__ */ R(H, { className: "size-3" })
						})
					] }, `c${i.id}`)),
					e.length + t.length === 0 && /* @__PURE__ */ R("span", {
						className: "text-sm text-subtle",
						children: "Nobody yet: add the coalition's alliances (or only ours, for an alliance-only SIG)."
					})
				]
			}),
			/* @__PURE__ */ R(f, {
				value: i,
				onChange: (e) => a(e.target.value),
				placeholder: "Find an alliance or corporation the site knows"
			}),
			o.length > 0 && /* @__PURE__ */ R("ul", {
				className: "max-h-48 divide-y divide-border overflow-auto border border-border",
				children: o.map((n) => /* @__PURE__ */ R("li", { children: /* @__PURE__ */ z("button", {
					type: "button",
					className: "w-full px-3 py-1.5 text-left text-sm hover:bg-hover",
					onClick: () => {
						n.kind === "alliance" && !e.some((e) => e.id === n.id) && r([...e, n], t), n.kind === "corporation" && !t.some((e) => e.id === n.id) && r(e, [...t, n]), a("");
					},
					children: [
						n.name,
						" ",
						/* @__PURE__ */ z("span", {
							className: "text-xs text-muted",
							children: [
								"[",
								n.ticker,
								"] · ",
								n.kind
							]
						})
					]
				}) }, `${n.kind}${n.id}`))
			})
		]
	});
}
function $({ label: e, value: t, onChange: n, hint: r, min: i = 0 }) {
	return /* @__PURE__ */ R(d, {
		label: e,
		hint: r,
		children: /* @__PURE__ */ R(f, {
			type: "number",
			min: i,
			value: t,
			onChange: (e) => n(Math.max(i, Number(e.target.value) || 0))
		})
	});
}
function rt({ draft: e, setDraft: t, data: n, saving: i, onSave: a }) {
	let o = (n) => t({
		...e,
		...n
	}), s = (t, n) => o({ questions: e.questions.map((e, r) => r === t ? {
		...e,
		...n
	} : e) }), l = (t, n) => {
		let r = [...e.questions], [i] = r.splice(t, 1);
		r.splice(t + n, 0, i), o({ questions: r });
	}, u = "space-y-4 border-t border-border pt-5";
	return /* @__PURE__ */ R(c, {
		open: !0,
		onOpenChange: (e) => !e && t(null),
		size: "xl",
		title: e.id ? `Edit ${e.name}` : "New program",
		footer: /* @__PURE__ */ z(L, { children: [/* @__PURE__ */ R(r, {
			variant: "ghost",
			onClick: () => t(null),
			children: "Cancel"
		}), /* @__PURE__ */ R(r, {
			variant: "primary",
			loading: i,
			onClick: a,
			children: "Save program"
		})] }),
		children: /* @__PURE__ */ z("div", {
			className: "space-y-6",
			children: [
				/* @__PURE__ */ z("div", {
					className: "grid gap-4 md:grid-cols-2",
					children: [/* @__PURE__ */ R(d, {
						label: "Name",
						required: !0,
						children: /* @__PURE__ */ R(f, {
							value: e.name,
							onChange: (e) => o({ name: e.target.value }),
							placeholder: "Black Ops SIG"
						})
					}), /* @__PURE__ */ R(d, {
						label: "Link name",
						required: !0,
						hint: `/public/p/sigs/${e.slug || "…"}`,
						children: /* @__PURE__ */ R(f, {
							value: e.slug,
							onChange: (e) => o({ slug: e.target.value.toLowerCase() }),
							placeholder: "blops",
							className: "font-mono"
						})
					})]
				}),
				/* @__PURE__ */ R(d, {
					label: "Description (Markdown)",
					hint: "On the SIG's public page and above its questions.",
					children: /* @__PURE__ */ R(S, {
						rows: 4,
						value: e.description,
						onChange: (e) => o({ description: e.target.value })
					})
				}),
				/* @__PURE__ */ z("div", {
					className: "flex flex-wrap gap-6 text-sm",
					children: [
						/* @__PURE__ */ z("label", {
							className: "inline-flex items-center gap-2",
							children: [/* @__PURE__ */ R(v, {
								checked: e.open,
								onCheckedChange: (e) => o({ open: e })
							}), " Taking requests"]
						}),
						/* @__PURE__ */ z("label", {
							className: "inline-flex items-center gap-2",
							children: [/* @__PURE__ */ R(v, {
								checked: e.link_enabled,
								onCheckedChange: (e) => o({ link_enabled: e })
							}), " Link on"]
						}),
						/* @__PURE__ */ z("label", {
							className: "inline-flex items-center gap-2",
							children: [/* @__PURE__ */ R(v, {
								checked: e.invite_only,
								onCheckedChange: (e) => o({ invite_only: e })
							}), " Invite only (vetters open requests)"]
						})
					]
				}),
				/* @__PURE__ */ z("div", {
					className: u,
					children: [
						/* @__PURE__ */ R("div", {
							className: "text-[13px] font-medium",
							children: "Stage groups"
						}),
						/* @__PURE__ */ R("p", {
							className: "text-xs text-muted",
							children: "Map these groups to Discord roles under Discord → Server setup; moving between them changes the roles at once."
						}),
						/* @__PURE__ */ z("div", {
							className: "grid gap-4 md:grid-cols-3",
							children: [
								/* @__PURE__ */ R(Q, {
									label: "Candidate",
									value: e.candidate_group,
									onChange: (e) => o({ candidate_group: e }),
									groups: n.groups,
									hint: "While their request is open"
								}),
								/* @__PURE__ */ R(Q, {
									label: "Probation",
									optional: !0,
									value: e.probation_group,
									onChange: (e) => o({ probation_group: e }),
									groups: n.groups,
									hint: "Optional, before Vetted"
								}),
								/* @__PURE__ */ R(Q, {
									label: "Vetted",
									value: e.vetted_group,
									onChange: (e) => o({ vetted_group: e }),
									groups: n.groups,
									hint: "Once approved"
								})
							]
						}),
						e.probation_group && /* @__PURE__ */ R($, {
							label: "Days on probation",
							value: e.probation_days,
							onChange: (e) => o({ probation_days: e })
						})
					]
				}),
				/* @__PURE__ */ z("div", {
					className: u,
					children: [
						/* @__PURE__ */ R("div", {
							className: "text-[13px] font-medium",
							children: "Vetting"
						}),
						/* @__PURE__ */ z("div", {
							className: "grid gap-4 md:grid-cols-3",
							children: [
								/* @__PURE__ */ R(Q, {
									label: "Vetter group",
									value: e.vetter_group,
									onChange: (e) => o({ vetter_group: e }),
									groups: n.groups,
									hint: "Its members with the Vet permission"
								}),
								/* @__PURE__ */ R($, {
									label: "Approvals needed",
									min: 1,
									value: e.approvals_needed,
									onChange: (e) => o({ approvals_needed: e })
								}),
								/* @__PURE__ */ z("label", {
									className: "inline-flex items-center gap-2 self-end pb-2 text-sm",
									children: [/* @__PURE__ */ R(v, {
										checked: e.veto,
										onCheckedChange: (e) => o({ veto: e })
									}), " One “reject” rejects"]
								})
							]
						}),
						/* @__PURE__ */ z("div", {
							className: "grid gap-4 md:grid-cols-3",
							children: [/* @__PURE__ */ z("label", {
								className: "inline-flex items-center gap-2 self-end pb-2 text-sm",
								children: [/* @__PURE__ */ R(v, {
									checked: e.vouches_allowed,
									onCheckedChange: (e) => o({ vouches_allowed: e })
								}), " Vetted members can vouch"]
							}), e.vouches_allowed && /* @__PURE__ */ R($, {
								label: "Vouches needed",
								value: e.vouches_required,
								onChange: (e) => o({ vouches_required: e })
							})]
						}),
						/* @__PURE__ */ z("div", {
							className: "grid gap-4 md:grid-cols-3",
							children: [/* @__PURE__ */ R($, {
								label: "Re-vet every (days)",
								value: e.revet_days,
								onChange: (e) => o({ revet_days: e }),
								hint: "0: never"
							}), e.revet_days > 0 && /* @__PURE__ */ R($, {
								label: "Re-vet grace (days)",
								min: 1,
								value: e.revet_grace_days,
								onChange: (e) => o({ revet_grace_days: e }),
								hint: "Not approved by then: they lose Vetted"
							})]
						})
					]
				}),
				/* @__PURE__ */ z("div", {
					className: u,
					children: [
						/* @__PURE__ */ R("div", {
							className: "text-[13px] font-medium",
							children: "Who may ask: the coalition"
						}),
						/* @__PURE__ */ R("p", {
							className: "text-xs text-muted",
							children: "Their main character's alliance or corporation must be on the list (or they're in one of the states or groups). Leaving takes them out of the program automatically."
						}),
						/* @__PURE__ */ R(nt, {
							alliances: e.allowed_alliances,
							corporations: e.allowed_corporations,
							onChange: (e, t) => o({
								allowed_alliances: e,
								allowed_corporations: t
							})
						}),
						/* @__PURE__ */ R(d, {
							label: "Or in one of these states",
							children: /* @__PURE__ */ R(tt, {
								all: n.states,
								value: e.allowed_states,
								onChange: (e) => o({ allowed_states: e })
							})
						}),
						/* @__PURE__ */ R(d, {
							label: "Or in one of these groups",
							children: /* @__PURE__ */ R(tt, {
								all: n.groups,
								value: e.allowed_groups,
								onChange: (e) => o({ allowed_groups: e })
							})
						}),
						/* @__PURE__ */ R($, {
							label: "Safety brake (%)",
							value: e.brake_percent,
							onChange: (e) => o({ brake_percent: Math.min(100, e) }),
							hint: "If one check would take out more than this share of the program (and at least 5 people), nobody goes until a manager confirms. 0: off."
						})
					]
				}),
				/* @__PURE__ */ z("div", {
					className: u,
					children: [
						/* @__PURE__ */ R("div", {
							className: "text-[13px] font-medium",
							children: "Requirements to ask"
						}),
						/* @__PURE__ */ R(qe, {
							value: e.requirements,
							onChange: (e) => o({ requirements: e })
						}),
						/* @__PURE__ */ z("label", {
							className: "inline-flex items-center gap-2 text-sm",
							children: [/* @__PURE__ */ R(v, {
								checked: e.show_requirements_public,
								onCheckedChange: (e) => o({ show_requirements_public: e })
							}), " Show the requirements on the public page"]
						}),
						/* @__PURE__ */ R(d, {
							label: "ESI scopes the SIG asks for",
							hint: "One per line; shown to candidates before they ask.",
							children: /* @__PURE__ */ R(S, {
								rows: 2,
								className: "font-mono text-xs",
								value: e.esi_scopes.join("\n"),
								onChange: (e) => o({ esi_scopes: e.target.value.split("\n") })
							})
						})
					]
				}),
				/* @__PURE__ */ z("div", {
					className: u,
					children: [
						/* @__PURE__ */ R("div", {
							className: "text-[13px] font-medium",
							children: "Questions"
						}),
						e.questions.map((t, n) => /* @__PURE__ */ z("div", {
							className: "space-y-3 border border-border bg-surface-2/40 p-3",
							children: [
								/* @__PURE__ */ z("div", {
									className: "flex gap-2",
									children: [
										/* @__PURE__ */ R(f, {
											value: t.label,
											onChange: (e) => s(n, { label: e.target.value }),
											placeholder: "Question",
											className: "flex-1",
											"aria-label": `Question ${n + 1}`
										}),
										/* @__PURE__ */ R(g, {
											value: t.kind,
											onChange: (e) => s(n, { kind: e.target.value }),
											options: Xe,
											className: "w-40",
											"aria-label": "Answer type"
										}),
										/* @__PURE__ */ R(r, {
											size: "icon-sm",
											variant: "ghost",
											disabled: n === 0,
											onClick: () => l(n, -1),
											"aria-label": "Move up",
											children: /* @__PURE__ */ R(fe, {})
										}),
										/* @__PURE__ */ R(r, {
											size: "icon-sm",
											variant: "ghost",
											disabled: n === e.questions.length - 1,
											onClick: () => l(n, 1),
											"aria-label": "Move down",
											children: /* @__PURE__ */ R(pe, {})
										}),
										/* @__PURE__ */ R(r, {
											size: "icon-sm",
											variant: "ghost",
											className: "text-danger-fg",
											onClick: () => o({ questions: e.questions.filter((e, t) => t !== n) }),
											"aria-label": "Remove question",
											children: /* @__PURE__ */ R(de, {})
										})
									]
								}),
								/* @__PURE__ */ z("div", {
									className: "grid gap-3 md:grid-cols-[1fr_auto]",
									children: [/* @__PURE__ */ R(f, {
										value: t.help,
										onChange: (e) => s(n, { help: e.target.value }),
										placeholder: "Hint (optional)",
										className: "text-xs"
									}), /* @__PURE__ */ z("label", {
										className: "inline-flex items-center gap-2 text-xs text-muted",
										children: [/* @__PURE__ */ R(v, {
											checked: t.required,
											onCheckedChange: (e) => s(n, { required: e })
										}), " Required"]
									})]
								}),
								t.kind === "choice" && /* @__PURE__ */ R(S, {
									rows: 3,
									value: t.choicesText ?? t.choices.join("\n"),
									onChange: (e) => s(n, { choicesText: e.target.value }),
									placeholder: "One choice per line",
									className: "font-mono text-xs"
								})
							]
						}, n)),
						/* @__PURE__ */ z(r, {
							onClick: () => o({ questions: [...e.questions, {
								id: "",
								label: "",
								help: "",
								kind: "text",
								choices: [],
								required: !1
							}] }),
							children: [/* @__PURE__ */ R(ue, {}), " Add question"]
						})
					]
				})
			]
		})
	});
}
//#endregion
//#region src/public.tsx
function it() {
	let { slug: e } = F(), t = te(), { data: o, isLoading: s, error: c } = M({
		queryKey: [
			"sigs",
			"public",
			e
		],
		queryFn: () => T.get(`${Fe}/program/${e}`),
		retry: !1
	});
	if (s) return /* @__PURE__ */ R(_, { className: "h-96" });
	if (c || !o) return /* @__PURE__ */ R(u, {
		icon: /* @__PURE__ */ R(U, {}),
		title: "This SIG isn't taking requests",
		description: "The link may be old, or switched off for now."
	});
	let l = [...o.alliances, ...o.corporations];
	return /* @__PURE__ */ z("div", {
		className: "mx-auto max-w-3xl",
		children: [/* @__PURE__ */ R(p, {
			icon: /* @__PURE__ */ R(U, {}),
			eyebrow: "Special interest group",
			title: o.name
		}), /* @__PURE__ */ R(i, { children: /* @__PURE__ */ z(a, {
			className: "space-y-5",
			children: [
				/* @__PURE__ */ z("p", {
					className: "text-sm text-muted",
					children: [
						"This is ",
						o.name,
						", run for the coalition. It is not recruitment into ",
						o.site,
						"."
					]
				}),
				o.description && /* @__PURE__ */ R(Me, {
					text: o.description,
					linkBase: "/p/sigs"
				}),
				l.length > 0 && /* @__PURE__ */ z("div", { children: [/* @__PURE__ */ R("div", {
					className: "mb-1.5 text-xs font-medium uppercase tracking-wider text-subtle",
					children: "Open to pilots whose main is in"
				}), /* @__PURE__ */ R("div", {
					className: "flex flex-wrap gap-1.5",
					children: l.map((e) => /* @__PURE__ */ z(n, { children: [e.name, e.ticker ? ` [${e.ticker}]` : ""] }, e.id))
				})] }),
				o.requirements && /* @__PURE__ */ z("div", { children: [/* @__PURE__ */ R("div", {
					className: "mb-1.5 text-xs font-medium uppercase tracking-wider text-subtle",
					children: "Requirements"
				}), /* @__PURE__ */ R("p", {
					className: "text-sm",
					children: o.requirements
				})] }),
				o.invite_only ? /* @__PURE__ */ R("p", {
					className: "text-sm text-muted",
					children: "Invite only: the SIG's vetters open requests for the pilots they want."
				}) : o.taking_requests ? t ? /* @__PURE__ */ R(P, {
					to: `${Y}/join/${o.slug}`,
					children: /* @__PURE__ */ R(r, {
						variant: "primary",
						children: "Request access"
					})
				}) : /* @__PURE__ */ R("a", {
					href: o.sign_in,
					children: /* @__PURE__ */ R(r, {
						variant: "primary",
						children: "Sign in with EVE Online to request access"
					})
				}) : /* @__PURE__ */ R("p", {
					className: "text-sm text-muted",
					children: "Not taking requests right now."
				})
			]
		}) })]
	});
}
//#endregion
//#region src/vetter.tsx
var at = [
	{
		value: "todo",
		label: "Needs my vote"
	},
	{
		value: "open",
		label: "Open"
	},
	{
		value: "approved",
		label: "Approved"
	},
	{
		value: "rejected",
		label: "Not approved"
	},
	{
		value: "withdrawn",
		label: "Withdrawn"
	},
	{
		value: "expired",
		label: "Ended"
	}
];
function ot() {
	let e = ne(), [a, s] = I("todo"), [c, l] = I(""), [d, f] = I(""), [h, v] = I(""), [S, E] = I(!1);
	ie(() => {
		let e = setTimeout(() => v(d.trim()), 300);
		return () => clearTimeout(e);
	}, [d]);
	let { data: D, isLoading: ee, error: O } = M({
		queryKey: [
			"sigs",
			"queue",
			a,
			c,
			h
		],
		queryFn: () => T.get(`${J}/queue?status=${a}&q=${encodeURIComponent(h)}${c ? `&program=${c}` : ""}`),
		refetchInterval: 6e4,
		retry: !1
	});
	return O ? /* @__PURE__ */ R(u, {
		icon: /* @__PURE__ */ R(V, {}),
		title: "You don't vet any SIG",
		description: "Vetters are the members of a program's vetter group who hold the Vet permission."
	}) : /* @__PURE__ */ z(L, { children: [
		/* @__PURE__ */ R(p, {
			eyebrow: "SIGs",
			title: "Vetting queue",
			icon: /* @__PURE__ */ R(V, {}),
			description: "Requests in the programs you vet. Open one to see the checks, vote and talk to the candidate.",
			actions: D && D.programs.length > 0 ? /* @__PURE__ */ z(r, {
				onClick: () => E(!0),
				children: [/* @__PURE__ */ R(ue, {}), " Open a request for someone"]
			}) : void 0
		}),
		D && D.flags.length > 0 && /* @__PURE__ */ z(i, {
			className: "mb-6",
			children: [/* @__PURE__ */ R(o, {
				title: /* @__PURE__ */ z("span", {
					className: "inline-flex items-center gap-2",
					children: [/* @__PURE__ */ R(_e, {}), " No longer meet the requirements"]
				}),
				description: "Flagged by the daily check. Nobody is removed for this: look at them and decide."
			}), /* @__PURE__ */ R("ul", {
				className: "divide-y divide-border",
				children: D.flags.map((e) => /* @__PURE__ */ z("li", {
					className: "flex items-start gap-3 px-card py-3 text-sm",
					children: [/* @__PURE__ */ R(t, {
						src: e.user.portrait,
						name: e.user.name,
						size: "sm"
					}), /* @__PURE__ */ z("div", {
						className: "flex-1",
						children: [/* @__PURE__ */ z("div", {
							className: "font-medium",
							children: [
								e.user.name,
								" ",
								/* @__PURE__ */ z("span", {
									className: "text-xs text-muted",
									children: ["· ", e.program.name]
								})
							]
						}), /* @__PURE__ */ R("ul", {
							className: "mt-1 list-disc pl-5 text-xs text-muted",
							children: e.failing.map((e) => /* @__PURE__ */ R("li", { children: e }, e))
						})]
					})]
				}, `${e.program.id}-${e.user.id}`))
			})]
		}),
		/* @__PURE__ */ z(i, { children: [/* @__PURE__ */ z("div", {
			className: "flex flex-wrap items-center gap-3 border-b border-border px-card py-3",
			children: [
				/* @__PURE__ */ R("div", {
					className: "flex flex-wrap gap-1",
					children: at.map((e) => /* @__PURE__ */ z("button", {
						type: "button",
						onClick: () => s(e.value),
						className: `inline-flex items-center gap-2 px-3 py-1.5 text-sm transition-colors ${a === e.value ? "bg-accent-soft text-text" : "text-muted hover:bg-hover hover:text-text"}`,
						children: [e.label, D && /* @__PURE__ */ R("span", {
							className: "font-mono text-[11px] text-subtle",
							children: D.counts[e.value] ?? 0
						})]
					}, e.value))
				}),
				D && D.programs.length > 1 && /* @__PURE__ */ z(g, {
					value: c,
					onChange: (e) => l(e.target.value),
					className: "w-48",
					"aria-label": "Program",
					children: [/* @__PURE__ */ R("option", {
						value: "",
						children: "Every program"
					}), D.programs.map((e) => /* @__PURE__ */ R("option", {
						value: e.id,
						children: e.name
					}, e.id))]
				}),
				/* @__PURE__ */ R(m, {
					value: d,
					onChange: (e) => f(e.target.value),
					placeholder: "Find a pilot",
					className: "ml-auto w-56",
					"aria-label": "Search requests"
				})
			]
		}), ee || !D ? /* @__PURE__ */ R("div", {
			className: "p-card",
			children: /* @__PURE__ */ R(_, { className: "h-40" })
		}) : D.items.length === 0 ? /* @__PURE__ */ R(u, {
			icon: /* @__PURE__ */ R(V, {}),
			title: "Nothing here",
			description: a === "todo" ? "You've voted on every open request." : void 0
		}) : /* @__PURE__ */ z(b, { children: [/* @__PURE__ */ R(y, { children: /* @__PURE__ */ z("tr", { children: [
			/* @__PURE__ */ R(C, { children: "Candidate" }),
			/* @__PURE__ */ R(C, { children: "Program" }),
			/* @__PURE__ */ R(C, { children: "Status" }),
			/* @__PURE__ */ R(C, { children: "Votes" }),
			/* @__PURE__ */ R(C, {
				align: "right",
				children: "Asked"
			})
		] }) }), /* @__PURE__ */ R("tbody", { children: D.items.map((r) => /* @__PURE__ */ z(w, {
			interactive: !0,
			onClick: () => e(`${Y}/requests/${r.id}`),
			children: [
				/* @__PURE__ */ R(x, { children: /* @__PURE__ */ z("div", {
					className: "flex items-center gap-3",
					children: [
						/* @__PURE__ */ R(t, {
							src: r.user.portrait,
							name: r.user.name,
							size: "sm"
						}),
						/* @__PURE__ */ R("span", {
							className: "font-medium",
							children: r.user.name
						}),
						r.kind === "revet" && /* @__PURE__ */ R(n, { children: "re-vet" })
					]
				}) }),
				/* @__PURE__ */ R(x, {
					className: "text-muted",
					children: r.program.name
				}),
				/* @__PURE__ */ R(x, { children: /* @__PURE__ */ R(X, { status: r.status }) }),
				/* @__PURE__ */ z(x, {
					className: "font-mono text-xs",
					children: [
						/* @__PURE__ */ R("span", {
							className: "text-success-fg",
							children: r.tally.approve
						}),
						"/",
						r.tally.approvals_needed,
						r.tally.reject > 0 && /* @__PURE__ */ z("span", {
							className: "ml-2 text-danger-fg",
							children: [r.tally.reject, " no"]
						}),
						r.my_vote && /* @__PURE__ */ z("span", {
							className: "ml-2 text-subtle",
							children: ["you: ", r.my_vote]
						})
					]
				}),
				/* @__PURE__ */ R(x, {
					align: "right",
					className: "text-xs text-muted",
					children: k(r.created_at)
				})
			]
		}, r.id)) })] })] }),
		S && D && /* @__PURE__ */ R(st, {
			programs: D.programs,
			onClose: () => E(!1)
		})
	] });
}
function st({ programs: e, onClose: n }) {
	let i = ne(), [a, o] = I(String(e[0]?.id ?? "")), [s, l] = I(""), { data: u = [] } = M({
		queryKey: [
			"sigs",
			"people",
			a,
			s
		],
		queryFn: () => T.get(`${J}/programs/${a}/people?q=${encodeURIComponent(s)}`),
		enabled: !!a && s.trim().length >= 3
	}), f = j({
		mutationFn: (e) => T.post(`${J}/programs/${a}/invite`, { user_id: e }),
		onSuccess: (e) => {
			A.success("Request opened; they've been told"), n(), i(`${Y}/requests/${e.id}`);
		},
		onError: (e) => A.error(e.message)
	});
	return /* @__PURE__ */ R(c, {
		open: !0,
		onOpenChange: (e) => !e && n(),
		title: "Open a request for someone",
		description: "For invite-only programs, or to start vetting someone you have in mind. They're told, and can answer the questions on their request.",
		children: /* @__PURE__ */ z("div", {
			className: "space-y-4",
			children: [
				/* @__PURE__ */ R(d, {
					label: "Program",
					children: /* @__PURE__ */ R(g, {
						value: a,
						onChange: (e) => o(e.target.value),
						children: e.map((e) => /* @__PURE__ */ R("option", {
							value: e.id,
							children: e.name
						}, e.id))
					})
				}),
				/* @__PURE__ */ R(d, {
					label: "Pilot",
					hint: "Their main character's name, at least three letters. They must have signed in here once.",
					children: /* @__PURE__ */ R(m, {
						value: s,
						onChange: (e) => l(e.target.value),
						placeholder: "Character name"
					})
				}),
				/* @__PURE__ */ z("ul", {
					className: "divide-y divide-border border border-border",
					children: [u.map((e) => /* @__PURE__ */ z("li", {
						className: "flex items-center gap-3 px-3 py-2 text-sm",
						children: [
							/* @__PURE__ */ R(t, {
								src: e.portrait,
								name: e.name,
								size: "sm"
							}),
							/* @__PURE__ */ z("span", {
								className: "flex-1",
								children: [e.name, /* @__PURE__ */ R("span", {
									className: "block text-xs text-muted",
									children: [e.corporation, e.alliance].filter(Boolean).join(" · ")
								})]
							}),
							/* @__PURE__ */ R(r, {
								size: "sm",
								loading: f.isPending,
								onClick: () => f.mutate(e.id),
								children: "Open request"
							})
						]
					}, e.id)), s.trim().length >= 3 && u.length === 0 && /* @__PURE__ */ R("li", {
						className: "px-3 py-2 text-sm text-muted",
						children: "Nobody found."
					})]
				})
			]
		})
	});
}
function ct() {
	let { id: e } = F(), t = N(), n = [
		"sigs",
		"request",
		e
	], { data: i, isLoading: a, error: o } = M({
		queryKey: n,
		queryFn: () => T.get(`${J}/requests/${e}`),
		retry: !1
	}), s = (e) => {
		t.setQueryData(n, e), t.invalidateQueries({ queryKey: ["sigs", "queue"] }), t.invalidateQueries({ queryKey: ["sigs", "me"] });
	};
	return o ? /* @__PURE__ */ R(u, {
		icon: /* @__PURE__ */ R(U, {}),
		title: "Request not found",
		action: /* @__PURE__ */ R(P, {
			to: Y,
			children: /* @__PURE__ */ R(r, { children: "Back" })
		})
	}) : a || !i ? /* @__PURE__ */ R(_, { className: "h-96" }) : i.user ? /* @__PURE__ */ R(ut, {
		data: i,
		onChange: s
	}) : /* @__PURE__ */ R(We, {
		data: i,
		onChange: s
	});
}
function lt({ data: e, onChange: t }) {
	let s = e.checks ?? {}, [l, u] = I(null), d = j({
		mutationFn: () => T.post(`${J}/requests/${e.id}/checks`),
		onSuccess: t,
		onError: (e) => A.error(e.message)
	}), f = [
		"open",
		"checks",
		"voting"
	].includes(e.status), p = (e, t, n) => /* @__PURE__ */ z("div", {
		className: "flex items-start justify-between gap-3 py-1.5 text-sm",
		children: [/* @__PURE__ */ R("span", {
			className: "text-muted",
			children: e
		}), /* @__PURE__ */ R("span", {
			className: n === "bad" ? "text-danger-fg" : n === "ok" ? "text-success-fg" : n === "muted" ? "text-subtle" : "",
			children: t
		})]
	});
	return /* @__PURE__ */ z(i, { children: [
		/* @__PURE__ */ R(o, {
			title: "Checks",
			description: `They only report; they never decide.${e.checks_at ? ` Run ${k(e.checks_at)}.` : ""}`,
			actions: f ? /* @__PURE__ */ z(r, {
				size: "sm",
				variant: "ghost",
				loading: d.isPending,
				onClick: () => d.mutate(),
				children: [!d.isPending && /* @__PURE__ */ R(ve, {}), " Run again"]
			}) : void 0
		}),
		/* @__PURE__ */ z(a, {
			className: "divide-y divide-border",
			children: [
				s.blacklist?.available ? p("Blacklist (characters, corps, alliances)", s.blacklist.matches ? /* @__PURE__ */ z("button", {
					type: "button",
					className: "underline",
					onClick: () => T.get(`${J}/requests/${e.id}/checks/blacklist`).then(u),
					children: [
						s.blacklist.matches,
						" match",
						s.blacklist.matches === 1 ? "" : "es",
						s.blacklist.banned ? `, ${s.blacklist.banned} banned` : "",
						" · open"
					]
				}) : "No matches", s.blacklist.matches ? "bad" : "ok") : p("Blacklist", "Plugin off", "muted"),
				s.spycheck?.available ? p("Spy Check", s.spycheck.scanned ? s.spycheck.findings ? `${s.spycheck.findings} finding${s.spycheck.findings === 1 ? "" : "s"}` : "No findings" : "Not scanned (not a member here)", s.spycheck.scanned ? s.spycheck.findings ? "bad" : "ok" : "muted") : p("Spy Check", "Plugin off", "muted"),
				s.account && /* @__PURE__ */ z(L, { children: [
					p("Characters", O(s.account.characters)),
					p("Oldest character", s.account.oldest_days == null ? "Unknown" : `${(s.account.oldest_days / 365.25).toFixed(1)} years`),
					p("Total skill points", s.account.total_sp == null ? "Unknown" : `${(s.account.total_sp / 1e6).toFixed(1)}M`),
					p("Logins", s.account.logins_broken.length ? `Broken: ${s.account.logins_broken.join(", ")}` : "All working", s.account.logins_broken.length ? "bad" : "ok"),
					p("Corp changes, last 12 months", O(s.account.corp_changes_12m), s.account.corp_changes_12m >= 4 ? "bad" : void 0)
				] }),
				s.discord?.available ? p("Discord", s.discord.linked ? s.discord.on_server ? "Linked, on the server" : "Linked, not on the server" : "Not linked", s.discord.linked && s.discord.on_server ? "ok" : "bad") : p("Discord", "Plugin off", "muted")
			]
		}),
		/* @__PURE__ */ R(c, {
			open: !!l,
			onOpenChange: (e) => !e && u(null),
			title: "Blacklist matches",
			description: "Opening this was written to the audit log.",
			children: /* @__PURE__ */ R("ul", {
				className: "space-y-2 text-sm",
				children: l?.items.map((e, t) => /* @__PURE__ */ z("li", {
					className: "border border-border p-2",
					children: [
						/* @__PURE__ */ R("span", {
							className: "font-medium",
							children: e.character
						}),
						" matches ",
						e.kind,
						" ",
						/* @__PURE__ */ R("span", {
							className: "font-medium",
							children: e.entry
						}),
						" ",
						/* @__PURE__ */ R(n, {
							tone: e.severity === "banned" ? "danger" : "warning",
							children: e.severity
						}),
						e.reason && /* @__PURE__ */ R("p", {
							className: "mt-1 text-xs text-muted",
							children: e.reason
						})
					]
				}, t))
			})
		})
	] });
}
function ut({ data: e, onChange: s }) {
	let [c, l] = I(e.my_vote ?? "approve"), [u, d] = I(e.votes?.find((e) => e.mine)?.note ?? ""), f = j({
		mutationFn: () => T.post(`${J}/requests/${e.id}/vote`, {
			choice: c,
			note: u
		}),
		onSuccess: (e) => {
			s(e), A.success(e.status === "approved" ? "Approved: they've been moved into the SIG" : e.status === "rejected" ? "Not approved: they've been told" : "Vote saved");
		},
		onError: (e) => A.error(e.message)
	}), m = [
		"open",
		"checks",
		"voting"
	].includes(e.status), g = e.tally, _ = e.user;
	return /* @__PURE__ */ z(L, { children: [
		/* @__PURE__ */ z(P, {
			to: `${Y}/queue`,
			className: "mb-4 inline-flex items-center gap-1.5 text-sm text-muted hover:text-text",
			children: [/* @__PURE__ */ R(me, {}), " Vetting queue"]
		}),
		/* @__PURE__ */ R(p, {
			eyebrow: `${e.program.name}${e.kind === "revet" ? " · re-vet" : ""}${e.invited ? ` · opened by ${e.opened_by}` : ""}`,
			title: _.name,
			description: `Asked ${D(e.created_at)}${e.due_at ? ` · re-vet due by ${D(e.due_at)}` : ""}${e.end_reason ? ` · ended: ${Z(e.end_reason)}` : ""}`,
			icon: _.portrait ? /* @__PURE__ */ R("img", {
				src: _.portrait,
				alt: "",
				className: "size-full object-cover"
			}) : /* @__PURE__ */ R(V, {}),
			actions: /* @__PURE__ */ R(X, { status: e.status })
		}),
		/* @__PURE__ */ z("div", {
			className: "grid gap-6 xl:grid-cols-[1fr_420px]",
			children: [/* @__PURE__ */ z("div", {
				className: "space-y-6",
				children: [
					/* @__PURE__ */ z(i, { children: [/* @__PURE__ */ R(o, {
						title: "Votes",
						description: `${g.approve} of ${g.approvals_needed} approvals${g.vouches_required ? ` · ${g.vouches} of ${g.vouches_required} vouches` : ""}${g.veto ? " · one “reject” rejects" : ""}. Only vetters see votes and notes.`
					}), /* @__PURE__ */ z(a, {
						className: "space-y-4",
						children: [(e.votes ?? []).length === 0 ? /* @__PURE__ */ R("p", {
							className: "text-sm text-muted",
							children: "No votes yet."
						}) : /* @__PURE__ */ R("ul", {
							className: "space-y-2",
							children: e.votes.map((e) => /* @__PURE__ */ z("li", {
								className: "flex items-start gap-3 text-sm",
								children: [/* @__PURE__ */ R(n, {
									tone: e.choice === "approve" ? "success" : e.choice === "reject" ? "danger" : "neutral",
									children: e.choice
								}), /* @__PURE__ */ z("span", {
									className: "flex-1",
									children: [/* @__PURE__ */ R("span", {
										className: "font-medium",
										children: e.voter
									}), e.note && /* @__PURE__ */ R("span", {
										className: "block text-xs text-muted whitespace-pre-line",
										children: e.note
									})]
								})]
							}, e.voter_id))
						}), m && (e.vote_refusal ? /* @__PURE__ */ R("p", {
							className: "text-sm text-muted",
							children: e.vote_refusal
						}) : /* @__PURE__ */ z("div", {
							className: "space-y-2 border-t border-border pt-4",
							children: [
								/* @__PURE__ */ R(h, {
									value: c,
									onChange: l,
									options: [
										{
											value: "approve",
											label: "Approve"
										},
										{
											value: "reject",
											label: "Reject"
										},
										{
											value: "abstain",
											label: "Abstain"
										}
									],
									"aria-label": "Your vote"
								}),
								/* @__PURE__ */ R(S, {
									rows: 2,
									value: u,
									onChange: (e) => d(e.target.value),
									placeholder: "A private note for the other vetters (optional)"
								}),
								/* @__PURE__ */ z(r, {
									variant: c === "reject" ? "solidDanger" : "primary",
									loading: f.isPending,
									onClick: () => f.mutate(),
									children: [
										!f.isPending && R(c === "reject" ? H : ae, {}),
										" ",
										e.my_vote ? "Change my vote" : "Vote"
									]
								})
							]
						}))]
					})] }),
					/* @__PURE__ */ z(i, { children: [/* @__PURE__ */ R(o, { title: "Answers" }), /* @__PURE__ */ z(a, {
						className: "space-y-5 text-sm",
						children: [(e.questions ?? []).length === 0 && /* @__PURE__ */ R("p", {
							className: "text-muted",
							children: "This program has no questions."
						}), (e.questions ?? []).map((e) => /* @__PURE__ */ z("div", { children: [/* @__PURE__ */ R("div", {
							className: "text-xs font-medium uppercase tracking-wider text-subtle",
							children: e.label
						}), /* @__PURE__ */ R("div", {
							className: "mt-1",
							children: /* @__PURE__ */ R(Le, { value: e.answer })
						})] }, e.id))]
					})] }),
					/* @__PURE__ */ z(i, { children: [/* @__PURE__ */ R(o, {
						title: "Notes and messages",
						description: "Internal notes stay with the vetters. Messages reach the candidate signed “Vetters”, never with your name."
					}), /* @__PURE__ */ R(a, { children: /* @__PURE__ */ R(Be, {
						messages: e.messages ?? [],
						vetter: !0,
						onSend: (t, n) => T.post(`${J}/requests/${e.id}/messages`, {
							text: t,
							internal: n
						}).then(s)
					}) })] })
				]
			}), /* @__PURE__ */ z("div", {
				className: "space-y-6",
				children: [
					/* @__PURE__ */ R(lt, {
						data: e,
						onChange: s
					}),
					(e.requirements ?? []).length > 0 && /* @__PURE__ */ z(i, { children: [/* @__PURE__ */ R(o, {
						title: "Requirements",
						description: "Checked now, against their synced data."
					}), /* @__PURE__ */ R(a, { children: /* @__PURE__ */ R(Re, { items: e.requirements }) })] }),
					(e.vouches ?? []).length > 0 && /* @__PURE__ */ z(i, { children: [/* @__PURE__ */ R(o, { title: `Vouches · ${e.vouches.length}` }), /* @__PURE__ */ R("ul", {
						className: "divide-y divide-border",
						children: e.vouches.map((e, t) => /* @__PURE__ */ z("li", {
							className: "px-card py-2.5 text-sm",
							children: [/* @__PURE__ */ R("span", {
								className: "font-medium",
								children: e.voucher
							}), e.note && /* @__PURE__ */ R("span", {
								className: "block text-xs text-muted",
								children: e.note
							})]
						}, t))
					})] }),
					/* @__PURE__ */ z(i, { children: [/* @__PURE__ */ R(o, {
						title: m ? `Characters · ${e.characters?.length ?? 0}` : "Characters",
						description: m ? "Their character sheets are open to this program's vetters while the request is open." : void 0
					}), m ? /* @__PURE__ */ R("ul", {
						className: "divide-y divide-border",
						children: (e.characters ?? []).map((e) => /* @__PURE__ */ z("li", {
							className: "flex items-center gap-3 px-card py-2.5",
							children: [
								/* @__PURE__ */ R(t, {
									src: e.portrait,
									name: e.name,
									size: "sm"
								}),
								/* @__PURE__ */ z("div", {
									className: "min-w-0 flex-1 text-sm",
									children: [
										/* @__PURE__ */ R("span", {
											className: "font-medium",
											children: e.name
										}),
										" ",
										e.main && /* @__PURE__ */ R(n, {
											tone: "accent",
											children: "main"
										}),
										" ",
										!e.login_ok && /* @__PURE__ */ R(n, {
											tone: "warning",
											children: "login expired"
										}),
										/* @__PURE__ */ z("div", {
											className: "truncate text-xs text-muted",
											children: [[e.corporation, e.alliance].filter(Boolean).join(" · ") || "No corporation", e.total_sp != null && ` · ${(e.total_sp / 1e6).toFixed(1)}M SP`]
										})
									]
								}),
								/* @__PURE__ */ R(P, {
									to: `/characters/${e.id}`,
									target: "_blank",
									className: "text-subtle hover:text-text",
									"aria-label": `Open ${e.name}'s character sheet`,
									children: /* @__PURE__ */ R(le, {})
								})
							]
						}, e.id))
					}) : /* @__PURE__ */ R(a, {
						className: "text-sm text-muted",
						children: "Shown only while the request is open, like their character sheets."
					})] }),
					(e.history ?? []).length > 0 && /* @__PURE__ */ z(i, { children: [/* @__PURE__ */ R(o, {
						title: "Earlier requests",
						description: "And why they ended."
					}), /* @__PURE__ */ R("ul", {
						className: "divide-y divide-border",
						children: e.history.map((e) => /* @__PURE__ */ R("li", { children: /* @__PURE__ */ z(P, {
							to: `/p/sigs/requests/${e.id}`,
							className: "flex items-center justify-between gap-3 px-card py-2.5 text-sm hover:bg-hover",
							children: [/* @__PURE__ */ z("span", { children: [D(e.created_at), e.end_reason && /* @__PURE__ */ z("span", {
								className: "ml-2 inline-flex items-center gap-1 text-xs text-warning-fg",
								children: [
									/* @__PURE__ */ R(be, { className: "size-3" }),
									" ",
									Z(e.end_reason)
								]
							})] }), /* @__PURE__ */ R(X, { status: e.status })]
						}) }, e.id))
					})] })
				]
			})]
		})
	] });
}
//#endregion
//#region src/index.tsx
function dt() {
	let { data: e, isLoading: t } = M({
		queryKey: [
			"sigs",
			"queue",
			"todo",
			"",
			""
		],
		queryFn: () => T.get(`${J}/queue?status=todo`),
		refetchInterval: 12e4,
		retry: !1
	});
	return t ? /* @__PURE__ */ R(_, { className: "h-16" }) : e ? /* @__PURE__ */ R(P, {
		to: `${Y}/queue`,
		className: "block",
		children: /* @__PURE__ */ z("div", {
			className: "flex items-end justify-between gap-6",
			children: [/* @__PURE__ */ z("div", { children: [
				/* @__PURE__ */ R("div", {
					className: "text-xs text-muted",
					children: "Need your vote"
				}),
				/* @__PURE__ */ R("div", {
					className: "mt-1 font-mono text-3xl font-semibold tabular-nums",
					children: e.counts.todo ?? 0
				}),
				/* @__PURE__ */ z("div", {
					className: "text-xs text-subtle",
					children: [e.counts.open ?? 0, " open"]
				})
			] }), e.flags.length > 0 && /* @__PURE__ */ z(n, {
				tone: "warning",
				children: [e.flags.length, " flagged"]
			})]
		})
	}) : /* @__PURE__ */ R("p", {
		className: "text-sm text-muted",
		children: "You don't vet any SIG."
	});
}
var ft = ee({
	routes: [
		{
			path: "",
			Component: Ve
		},
		{
			path: "join/:slug",
			Component: Ue
		},
		{
			path: "requests/:id",
			Component: ct
		},
		{
			path: "queue",
			Component: ot
		},
		{
			path: "programs",
			Component: et
		}
	],
	publicRoutes: [{
		path: ":slug",
		Component: it
	}],
	widgets: [{
		id: "queue",
		title: "SIG vetting",
		Component: dt,
		size: "sm",
		order: 32,
		permission: "sigs.vet"
	}]
});
//#endregion
export { ft as default };

export const classes = ["!data","!o","---","--site-accent","-c","-ml-5","@conduit/sdk","@tanstack/react-query","[&_p]:text-muted","a","above","abstain","accent","accent-[var(--site-accent)]","access","account","action","actions","active","add","address","after","again","against","align","align-top","aligns","all","alliance","alliance-only","alliances","allowed_alliances","allowed_corporations","allowed_groups","allowed_states","also","alt","an","and","another","answer","answers","any","anyone","approvals","approvals_needed","approve","approved","are","aren","aria-label","aria-pressed","as","ask","asked","asking","asks","async","at","audit","author","available","await","bad","banned","batchId","be","been","before","belong","between","bg-accent-soft","bg-border","bg-hover","bg-surface-2","bg-surface-2/40","bg-surface-2/60","bg-warning-soft/60","birthday","blank","block","blops","body","bool","boolean","border","border-accent","border-accent/50","border-b","border-border","border-l-2","border-t","border-warning/30","bounded","brake","brake_percent","builds","but","button","by","byKey","can","candidate","candidate_group","candidates","cannot","catch","category","center","change","changes","character","characters","check","checkbox","checked","checklist","checks","checks_at","children","choice","choices","choicesText","className","coalition","code","confirm","confirmLabel","confirming","const","continuation","control","conversation","copied","corp_changes_12m","corporation","corporations","counts","crafted","created_at","ctrlKey","ctx","current","currentColor","cx","cy","daily","danger","data","data-lang","data_stale","day","decided_at","decides","decoration-accent/40","default","description","descriptions","disabled","divide-border","divide-y","do","don","done","down","draft","due","due_at","editor","elements","else","enabled","end_reason","ended","ended_at","entities","entry","error","es","esi_scopes","event","every","expired","export","extends","eyebrow","fail","failing","false","fence","few","field","fill","finally","findings","finds","first","first:mt-0","flagged","flagged_at","flags","flex","flex-1","flex-wrap","font-medium","font-mono","font-semibold","footer","for","form","found","from","full","fully","function","gap-1","gap-1.5","gap-2","gap-3","gap-4","gap-6","get","ghost","go","goes","grace","granted","grid","group","groups","h-16","h-40","h-64","h-96","h-px","h2","h3","h4","h5","has","have","header","heading","height","held","help","here","hint","history","hits","hold","hover:bg-hover","hover:border-accent/60","hover:no-underline","hover:text-text","how","href","i","icon","icon-sm","icons","id","ids","if","images","import","in","inCode","indent","indented","index","info","injects","inline","inline-flex","instanceof","int","interactive","interest","interface","internal","into","invite","invite-only","invite_only","invited","is","isLoading","isPending","is_vetter","isn","it","item","items","items-center","items-end","items-start","its","join","join_page","joined","joins","justify-between","k","key","kind","know","knows","l","label","last","lazy","leading-relaxed","least","left","left_coalition","length","let","level","like","line","lines","link","linkBase","linkOf","link_enabled","linked","links","list","list-decimal","list-disc","list-none","listed","loading","login","login_ok","logins","logins_broken","long","longer","look","looking","looks","lose","m","m12","m15.477","m18","m21.73","m21.854","m6","m9","main","mains","make","manage","manager","manages","manages_access","many","match","matches","matching","max","max-h-40","max-h-48","max-h-[480px]","max-w-3xl","max-w-full","max-w-sm","max-w-xs","may","mb-1.5","mb-4","mb-6","md","md:grid-cols-2","md:grid-cols-3","md:grid-cols-[1fr_auto]","me","meet","member","members","memberships","message","messages","min","min-w-0","mine","ml-0.5","ml-2","ml-auto","months","more","move","moved","moving","mt-0.5","mt-1","mt-3","mt-4","mt-6","mt-8","multiple","must","mutationFn","muted","mx-auto","my","my-2","my_vote","n","name","navigate","needed","negate","neutral","never","new","next","no","no-referrer","no-underline","nobody","none","noreferrer","not","not_eligible","note","notes","null","number","object-cover","of","off","ok","ol","old","oldest_days","on","onChange","onCheckedChange","onClick","onClose","onConfirm","onError","onKeyDown","onOpenChange","onSave","onSend","onSuccess","on_server","once","one","only","open","openReqs","open_requests","opened","optional","optionally","options","or","order","ordered","origin","other","out","outside","overflow-auto","overflow-x-auto","own","p","p-2","p-3","p-card","page","para","params","part","patch","path","pb-2","pending_batch","people","per","permission","person","pick","picked","pilot","pilots","pl-4","pl-5","placeholder","plugin","points","population","portrait","post","previous","primary","private","probation","probation_days","probation_group","probation_until","program","programs","pt-4","pt-5","public","publicRoutes","put","px-1","px-2","px-3","px-card","py-0.5","py-1","py-1.5","py-2","py-2.5","py-3","q","qc","qs","queryFn","queryKey","question","questions","queue","quote","re","re-vet","reach","react","react-router","readOnly","readers","reads","reason","recruitment","referrerPolicy","refetchInterval","refresh","reject","rejected","rejects","rel","removals","removed","rendered","renderer","request","requested","requests","required","requirement","requirements","requirements_met","requirements_text","rerun","rest","retry","return","revet","revet_at","revet_days","revet_expired","revet_grace_days","review","right","roles","root","round","routes","row","rows","rule","rule-options","rule-types","rules","run","running","rx","ry","s","safe","safety","same","save","saved","saving","says","scanned","scopes","scroll-mt-24","search","secondary","section","see","seen","sees","self-end","send","sends","server","servers","set","setBusy","setChoice","setDeleting","setDraft","setEvidence","setInternal","setInviting","setNote","setProgram","setQ","setSearch","setSlugEdit","setStatus","setTarget","setText","setValues","setWithdrawing","severity","share","sheet","sheets","ship","ship_group","show_requirements_public","shown","shrink-0","side","sign","signed","sigs","since","single","site","sites","size","size-3","size-3.5","size-4","size-full","skill","skills","slow","slug","slugEdit","slugify","sm","small","so","solidDanger","someone","something","space-y-1","space-y-1.5","space-y-2","space-y-3","space-y-4","space-y-5","space-y-6","spec","src","stack","stage","staleTime","start","starts","state","states","status","stay","stays","stops","straight","string","stroke","strokeLinecap","strokeLinejoin","strokeWidth","style","success","switched","synced","t","tabIndex","table","tabular-nums","take","taken","takes","taking","taking_requests","talk","target","task","text","text-2xl","text-3xl","text-[0.9em]","text-[11px]","text-[13px]","text-[15px]","text-accent-ink","text-base","text-center","text-danger-fg","text-left","text-muted","text-right","text-sm","text-subtle","text-success-fg","text-text","text-warning-fg","text-xl","text-xs","than","that","the","their","them","then","there","these","they","this","three","through","tick","ticker","time","title","to","toast","todo","token","told","tone","total_sp","tracking-[0.12em]","tracking-[0.1em]","tracking-wider","transition-colors","tree","true","truncate","try","type","types","ul","undefined","under","underline","underline-offset-4","unless","until","up","updated_at","uppercase","url","use","useCurrentUser","useParams","useQuery","useQueryClient","useState","used","user","userId","user_id","v","value","values","variant","ve","vet","veto","vets","vetted","vetted_group","vetter","vetter_group","vetters","vetting","viewBox","void","vote","vote_refusal","voted","voter","voter_id","votes","voting","vouch","vouchable","vouched","voucher","vouches","vouches_allowed","vouches_required","vouching","w-40","w-48","w-56","w-full","wait","walks","wallet","want","warning","was","what","whatever","when","where","which","while","whitespace-pre-line","who","whose","why","widgets","width","with","withdrawn","won","words","working","would","write","writes","written","x","x1","x2","xX","xl","xl:grid-cols-2","xl:grid-cols-[1fr_380px]","xl:grid-cols-[1fr_420px]","y1","y2","years","yes","yesno","yet","you","your"];
