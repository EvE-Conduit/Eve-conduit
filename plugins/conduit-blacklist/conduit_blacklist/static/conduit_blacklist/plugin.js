import { Badge as e, Button as t, Card as n, CardBody as r, CardHeader as i, ConfirmDialog as a, Dialog as o, DiscordPings as s, EmptyState as c, Field as l, Input as u, PageHeader as d, SearchInput as f, Segmented as p, Select as m, Skeleton as h, THead as g, TabPanel as _, Table as v, Tabs as y, Td as b, Textarea as x, Th as S, Tr as C, api as w, date as T, dateTime as E, definePlugin as D, timeAgo as O, toast as k, useHasPerm as ee } from "@conduit/sdk";
import { useMutation as A, useQuery as j, useQueryClient as M } from "@tanstack/react-query";
import { useState as N } from "react";
import { Link as P, useNavigate as F, useParams as te } from "react-router";
import { Fragment as I, jsx as L, jsxs as R } from "react/jsx-runtime";
// src/icons.tsx
function z({ children: e, className: t = "size-4" }) {
	return /* @__PURE__ */ L("svg", {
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
var B = (e) => /* @__PURE__ */ R(z, {
	...e,
	children: [
		/* @__PURE__ */ L("path", { d: "M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z" }),
		/* @__PURE__ */ L("path", { d: "m14.5 9.5-5 5" }),
		/* @__PURE__ */ L("path", { d: "m9.5 9.5 5 5" })
	]
}), V = (e) => /* @__PURE__ */ R(z, {
	...e,
	children: [/* @__PURE__ */ L("path", { d: "M5 12h14" }), /* @__PURE__ */ L("path", { d: "M12 5v14" })]
}), ne = (e) => /* @__PURE__ */ R(z, {
	...e,
	children: [/* @__PURE__ */ L("path", { d: "m12 19-7-7 7-7" }), /* @__PURE__ */ L("path", { d: "M19 12H5" })]
}), H = (e) => /* @__PURE__ */ R(z, {
	...e,
	children: [
		/* @__PURE__ */ L("path", { d: "M3 6h18" }),
		/* @__PURE__ */ L("path", { d: "M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6" }),
		/* @__PURE__ */ L("path", { d: "M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2" })
	]
}), re = (e) => /* @__PURE__ */ L(z, {
	...e,
	children: /* @__PURE__ */ L("path", { d: "M21.17 6.81a1 1 0 0 0-3.99-3.99L3.84 16.17a2 2 0 0 0-.5.83l-1.32 4.35a.5.5 0 0 0 .62.62l4.35-1.32a2 2 0 0 0 .83-.5z" })
}), U = (e) => /* @__PURE__ */ L(z, {
	...e,
	children: /* @__PURE__ */ L("path", { d: "M20 6 9 17l-5-5" })
}), W = (e) => /* @__PURE__ */ R(z, {
	...e,
	children: [/* @__PURE__ */ L("circle", {
		cx: "11",
		cy: "11",
		r: "8"
	}), /* @__PURE__ */ L("path", { d: "m21 21-4.3-4.3" })]
}), ie = (e) => /* @__PURE__ */ R(z, {
	...e,
	children: [
		/* @__PURE__ */ L("path", { d: "m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3" }),
		/* @__PURE__ */ L("path", { d: "M12 9v4" }),
		/* @__PURE__ */ L("path", { d: "M12 17h.01" })
	]
}), G = (e) => String(e).padStart(2, "0");
function ae(e) {
	if (!e) return "";
	let t = new Date(e);
	return `${t.getFullYear()}-${G(t.getMonth() + 1)}-${G(t.getDate())}T${G(t.getHours())}:${G(t.getMinutes())}`;
}
function K(e) {
	return e ? new Date(e).toISOString() : null;
}
// src/index.tsx
var q = "/api/p/blacklist", J = {
	character: "Character",
	corporation: "Corporation",
	alliance: "Alliance"
}, oe = {
	linked: "Linked",
	applied: "Applied",
	check: "Regular check"
};
function Y({ severity: t }) {
	return t === "banned" ? /* @__PURE__ */ L(e, {
		tone: "danger",
		children: "Banned"
	}) : /* @__PURE__ */ L(e, {
		tone: "warning",
		children: "Watch"
	});
}
function X({ src: e, round: t }) {
	return /* @__PURE__ */ L("img", {
		src: e,
		alt: "",
		className: `size-8 shrink-0 ${t ? "rounded-full" : "rounded"}`,
		loading: "lazy"
	});
}
function se() {
	let [t, i] = N(""), [a, o] = N(""), [s, l] = N("active"), { data: u, isLoading: d } = j({
		queryKey: [
			"blacklist",
			"entries",
			s,
			a,
			t
		],
		queryFn: () => w.get(`${q}/entries?status=${s}&kind=${a}&q=${encodeURIComponent(t)}`)
	});
	return /* @__PURE__ */ R(n, { children: [/* @__PURE__ */ R("div", {
		className: "flex flex-wrap items-center gap-2 border-b border-border p-3",
		children: [
			/* @__PURE__ */ L(f, {
				value: t,
				onChange: (e) => i(e.target.value),
				placeholder: "Search names and reasons",
				className: "w-64"
			}),
			/* @__PURE__ */ L(m, {
				value: a,
				onChange: (e) => o(e.target.value),
				className: "w-44",
				"aria-label": "Kind",
				options: [{
					value: "",
					label: "Everything"
				}, ...Object.entries(J).map(([e, t]) => ({
					value: e,
					label: t
				}))]
			}),
			/* @__PURE__ */ L(p, {
				value: s,
				onChange: l,
				options: [
					{
						value: "active",
						label: "Active"
					},
					{
						value: "expired",
						label: "Expired"
					},
					{
						value: "all",
						label: "All"
					}
				]
			})
		]
	}), d || !u ? /* @__PURE__ */ L(r, { children: /* @__PURE__ */ L(h, { className: "h-40" }) }) : u.items.length === 0 ? /* @__PURE__ */ L(c, {
		icon: /* @__PURE__ */ L(B, {}),
		title: t || a || s !== "active" ? "Nothing matches" : "The blacklist is empty"
	}) : /* @__PURE__ */ R(v, { children: [/* @__PURE__ */ L(g, { children: /* @__PURE__ */ R("tr", { children: [
		/* @__PURE__ */ L(S, { children: "Name" }),
		/* @__PURE__ */ L(S, { children: "Severity" }),
		/* @__PURE__ */ L(S, { children: "Reason" }),
		/* @__PURE__ */ L(S, { children: "Added" }),
		/* @__PURE__ */ L(S, { children: "Expires" }),
		/* @__PURE__ */ L(S, {
			align: "right",
			children: "Warnings"
		})
	] }) }), /* @__PURE__ */ L("tbody", { children: u.items.map((t) => /* @__PURE__ */ R(C, { children: [
		/* @__PURE__ */ L(b, { children: /* @__PURE__ */ R(P, {
			to: `/p/blacklist/entries/${t.id}`,
			className: "flex items-center gap-3 hover:text-accent-ink",
			children: [/* @__PURE__ */ L(X, {
				src: t.image,
				round: t.kind === "character"
			}), /* @__PURE__ */ R("span", { children: [/* @__PURE__ */ L("span", {
				className: "block font-medium",
				children: t.name
			}), /* @__PURE__ */ L("span", {
				className: "block text-xs text-muted",
				children: J[t.kind]
			})] })]
		}) }),
		/* @__PURE__ */ L(b, { children: /* @__PURE__ */ L(Y, { severity: t.severity }) }),
		/* @__PURE__ */ L(b, {
			className: "max-w-md truncate text-muted",
			title: t.reason,
			children: t.reason || "—"
		}),
		/* @__PURE__ */ R(b, {
			className: "text-muted",
			children: [T(t.created_at), t.added_by ? ` · ${t.added_by}` : ""]
		}),
		/* @__PURE__ */ L(b, {
			className: "text-muted",
			children: t.expires_at ? t.expired ? `Expired ${T(t.expires_at)}` : T(t.expires_at) : "Never"
		}),
		/* @__PURE__ */ L(b, {
			numeric: !0,
			children: t.open_matches > 0 ? /* @__PURE__ */ L(e, {
				tone: "danger",
				children: t.open_matches
			}) : /* @__PURE__ */ L("span", {
				className: "text-subtle",
				children: "0"
			})
		})
	] }, t.id)) })] })] });
}
function Z({ items: e, onResolve: n }) {
	return /* @__PURE__ */ R(v, { children: [/* @__PURE__ */ L(g, { children: /* @__PURE__ */ R("tr", { children: [
		/* @__PURE__ */ L(S, { children: "Character" }),
		/* @__PURE__ */ L(S, { children: "Account" }),
		/* @__PURE__ */ L(S, { children: "Blacklisted as" }),
		/* @__PURE__ */ L(S, { children: "Found" }),
		/* @__PURE__ */ L(S, { align: "right" })
	] }) }), /* @__PURE__ */ L("tbody", { children: e.map((e) => /* @__PURE__ */ R(C, { children: [
		/* @__PURE__ */ L(b, { children: /* @__PURE__ */ R("span", {
			className: "flex items-center gap-3",
			children: [/* @__PURE__ */ L(X, {
				src: e.portrait,
				round: !0
			}), /* @__PURE__ */ L("span", {
				className: "font-medium",
				children: e.character_name
			})]
		}) }),
		/* @__PURE__ */ L(b, { children: e.user }),
		/* @__PURE__ */ L(b, { children: /* @__PURE__ */ R(P, {
			to: `/p/blacklist/entries/${e.entry.id}`,
			className: "inline-flex items-center gap-2 hover:text-accent-ink",
			children: [
				e.entry.name,
				" ",
				/* @__PURE__ */ L("span", {
					className: "text-xs text-muted",
					children: J[e.entry.kind]
				}),
				" ",
				/* @__PURE__ */ L(Y, { severity: e.entry.severity })
			]
		}) }),
		/* @__PURE__ */ R(b, {
			className: "text-muted",
			children: [
				O(e.found_at),
				" · ",
				oe[e.source]
			]
		}),
		/* @__PURE__ */ L(b, {
			align: "right",
			children: e.resolved_at ? /* @__PURE__ */ R("span", {
				className: "inline-flex items-center gap-2 text-xs text-muted",
				children: [
					"Dealt with",
					e.resolved_by ? ` by ${e.resolved_by}` : "",
					/* @__PURE__ */ L(t, {
						size: "xs",
						variant: "ghost",
						onClick: () => n(e, !1),
						children: "Reopen"
					})
				]
			}) : /* @__PURE__ */ R(t, {
				size: "sm",
				onClick: () => n(e, !0),
				children: [/* @__PURE__ */ L(U, {}), " Dealt with"]
			})
		})
	] }, e.id)) })] });
}
function Q() {
	let e = M();
	return A({
		mutationFn: ({ m: e, resolved: t }) => w.post(`${q}/matches/${e.id}`, { resolved: t }),
		onSuccess: () => e.invalidateQueries({ queryKey: ["blacklist"] }),
		onError: (e) => k.error(e.message)
	});
}
function ce() {
	let [e, t] = N("open"), i = Q(), a = ee("blacklist.manage_blacklist"), { data: o, isLoading: l } = j({
		queryKey: [
			"blacklist",
			"matches",
			e
		],
		queryFn: () => w.get(`${q}/matches?status=${e}`)
	});
	return /* @__PURE__ */ R("div", {
		className: "space-y-4",
		children: [/* @__PURE__ */ R(n, { children: [/* @__PURE__ */ R("div", {
			className: "flex items-center justify-between gap-3 border-b border-border p-3",
			children: [/* @__PURE__ */ L("p", {
				className: "text-sm text-muted",
				children: "Members' and applicants' characters that are blacklisted, or in a blacklisted corporation or alliance."
			}), /* @__PURE__ */ L(p, {
				value: e,
				onChange: t,
				options: [{
					value: "open",
					label: "Open"
				}, {
					value: "resolved",
					label: "Dealt with"
				}]
			})]
		}), l || !o ? /* @__PURE__ */ L(r, { children: /* @__PURE__ */ L(h, { className: "h-32" }) }) : o.items.length === 0 ? /* @__PURE__ */ L(c, {
			icon: /* @__PURE__ */ L(U, {}),
			title: e === "open" ? "No open warnings" : "Nothing dealt with yet",
			description: e === "open" ? "Characters are checked when they're linked, when someone applies and every hour." : void 0
		}) : /* @__PURE__ */ L(Z, {
			items: o.items,
			onResolve: (e, t) => i.mutate({
				m: e,
				resolved: t
			})
		})] }), a && /* @__PURE__ */ L(s, {
			plugin: "blacklist",
			className: "panel p-card"
		})]
	});
}
function le() {
	let [e, a] = N(""), o = A({
		mutationFn: (e) => w.get(`${q}/check?q=${encodeURIComponent(e)}`),
		onError: (e) => k.error(e.message)
	});
	return /* @__PURE__ */ R(n, { children: [/* @__PURE__ */ L(i, {
		title: "Check a name",
		description: "Someone who hasn't registered yet? Type their exact character, corporation or alliance name. Characters are checked with their current corporation and alliance."
	}), /* @__PURE__ */ R(r, {
		className: "space-y-4",
		children: [
			/* @__PURE__ */ R("form", {
				className: "flex gap-2",
				onSubmit: (t) => {
					t.preventDefault(), e.trim().length >= 3 && o.mutate(e.trim());
				},
				children: [/* @__PURE__ */ L(u, {
					value: e,
					onChange: (e) => a(e.target.value),
					placeholder: "Exact name",
					className: "max-w-sm"
				}), /* @__PURE__ */ R(t, {
					type: "submit",
					loading: o.isPending,
					children: [/* @__PURE__ */ L(W, {}), " Check"]
				})]
			}),
			o.data && o.data.length === 0 && /* @__PURE__ */ L("p", {
				className: "text-sm text-muted",
				children: "EVE knows nobody by that exact name."
			}),
			o.data?.map((e) => /* @__PURE__ */ R("div", {
				className: "flex items-start gap-3 rounded-lg border border-border p-3",
				children: [/* @__PURE__ */ L(X, {
					src: e.image,
					round: e.kind === "character"
				}), /* @__PURE__ */ R("div", {
					className: "min-w-0 flex-1",
					children: [/* @__PURE__ */ R("div", {
						className: "font-medium",
						children: [
							e.name,
							" ",
							/* @__PURE__ */ L("span", {
								className: "text-xs font-normal text-muted",
								children: J[e.kind]
							})
						]
					}), (e.entries ?? []).length === 0 ? /* @__PURE__ */ L("div", {
						className: "mt-1 text-sm text-success-fg",
						children: "Not blacklisted"
					}) : /* @__PURE__ */ L("ul", {
						className: "mt-1 space-y-1 text-sm",
						children: e.entries.map((t) => /* @__PURE__ */ R("li", {
							className: "flex flex-wrap items-center gap-2",
							children: [
								/* @__PURE__ */ L(Y, { severity: t.severity }),
								/* @__PURE__ */ L(P, {
									to: `/p/blacklist/entries/${t.id}`,
									className: "hover:text-accent-ink",
									children: t.name
								}),
								/* @__PURE__ */ R("span", {
									className: "text-muted",
									children: [
										t.kind === e.kind && t.eve_id === e.eve_id ? "" : `(their ${t.kind})`,
										" ",
										t.reason
									]
								})
							]
						}, t.id))
					})]
				})]
			}, `${e.kind}:${e.eve_id}`))
		]
	})] });
}
function $({ severity: e, reason: t, expires: n, set: r }) {
	return /* @__PURE__ */ R(I, { children: [
		/* @__PURE__ */ L(l, {
			label: "Severity",
			hint: "Banned: they must not join. Watch: keep an eye on them.",
			children: /* @__PURE__ */ L("div", { children: /* @__PURE__ */ L(p, {
				value: e,
				onChange: (e) => r({ severity: e }),
				options: [{
					value: "banned",
					label: "Banned"
				}, {
					value: "watch",
					label: "Watch"
				}]
			}) })
		}),
		/* @__PURE__ */ L(l, {
			label: "Reason",
			hint: "Only people who can see the blacklist read this.",
			children: /* @__PURE__ */ L(x, {
				rows: 3,
				value: t,
				onChange: (e) => r({ reason: e.target.value }),
				placeholder: "Awoxed a fleet in Delve, March 2026"
			})
		}),
		/* @__PURE__ */ L(l, {
			label: "Expires (optional)",
			hint: "Left empty, it never runs out.",
			children: /* @__PURE__ */ L(u, {
				type: "datetime-local",
				value: n,
				onChange: (e) => r({ expires: e.target.value }),
				className: "w-60"
			})
		})
	] });
}
function ue({ onClose: e }) {
	let n = M(), r = F(), [i, a] = N(""), [s, c] = N(null), [d, f] = N({
		severity: "banned",
		reason: "",
		expires: ""
	}), p = A({
		mutationFn: (e) => w.get(`${q}/lookup?q=${encodeURIComponent(e)}`),
		onError: (e) => k.error(e.message)
	}), m = A({
		mutationFn: () => w.post(`${q}/entries`, {
			kind: s.kind,
			eve_id: s.eve_id,
			severity: d.severity,
			reason: d.reason,
			expires_at: K(d.expires)
		}),
		onSuccess: (e) => {
			n.invalidateQueries({ queryKey: ["blacklist"] }), k.success(`${e.name} is on the blacklist`), r(`/p/blacklist/entries/${e.id}`);
		},
		onError: (e) => k.error(e.message)
	});
	return /* @__PURE__ */ L(o, {
		open: !0,
		onOpenChange: (t) => !t && e(),
		title: "Add to the blacklist",
		description: "Registered members it covers are looked for straight away.",
		size: "lg",
		footer: /* @__PURE__ */ R(I, { children: [/* @__PURE__ */ L(t, {
			variant: "ghost",
			onClick: e,
			children: "Cancel"
		}), /* @__PURE__ */ R(t, {
			variant: "primary",
			disabled: !s,
			loading: m.isPending,
			onClick: () => m.mutate(),
			children: [/* @__PURE__ */ L(V, {}), " Add"]
		})] }),
		children: /* @__PURE__ */ R("div", {
			className: "space-y-5",
			children: [
				/* @__PURE__ */ L(l, {
					label: "Who",
					hint: "The exact character, corporation or alliance name.",
					children: /* @__PURE__ */ R("form", {
						className: "flex gap-2",
						onSubmit: (e) => {
							e.preventDefault(), i.trim().length >= 3 && p.mutate(i.trim());
						},
						children: [/* @__PURE__ */ L(u, {
							value: i,
							onChange: (e) => a(e.target.value),
							placeholder: "Exact name"
						}), /* @__PURE__ */ R(t, {
							type: "submit",
							loading: p.isPending,
							children: [/* @__PURE__ */ L(W, {}), " Find"]
						})]
					})
				}),
				p.data && p.data.length === 0 && /* @__PURE__ */ L("p", {
					className: "text-sm text-muted",
					children: "EVE knows nobody by that exact name."
				}),
				(p.data ?? []).length > 0 && /* @__PURE__ */ L("div", {
					className: "divide-y divide-border rounded-lg border border-border",
					children: p.data.map((e) => /* @__PURE__ */ R("label", {
						className: `flex items-center gap-3 px-3 py-2.5 text-sm ${e.entry_id ? "opacity-60" : "cursor-pointer"}`,
						children: [
							/* @__PURE__ */ L("input", {
								type: "radio",
								name: "who",
								disabled: !!e.entry_id,
								checked: s?.eve_id === e.eve_id && s.kind === e.kind,
								onChange: () => c(e)
							}),
							/* @__PURE__ */ L(X, {
								src: e.image,
								round: e.kind === "character"
							}),
							/* @__PURE__ */ R("span", {
								className: "flex-1",
								children: [
									e.name,
									" ",
									/* @__PURE__ */ L("span", {
										className: "text-xs text-muted",
										children: J[e.kind]
									})
								]
							}),
							e.entry_id && /* @__PURE__ */ L(P, {
								to: `/p/blacklist/entries/${e.entry_id}`,
								className: "text-xs text-accent-ink",
								children: "Already on it"
							})
						]
					}, `${e.kind}:${e.eve_id}`))
				}),
				/* @__PURE__ */ L($, {
					...d,
					set: (e) => f({
						...d,
						...e
					})
				})
			]
		})
	});
}
function de({ entry: e, onClose: n }) {
	let r = M(), [i, a] = N({
		severity: e.severity,
		reason: e.reason,
		expires: ae(e.expires_at)
	}), s = A({
		mutationFn: () => w.put(`${q}/entries/${e.id}`, {
			severity: i.severity,
			reason: i.reason,
			expires_at: K(i.expires)
		}),
		onSuccess: () => {
			r.invalidateQueries({ queryKey: ["blacklist"] }), n();
		},
		onError: (e) => k.error(e.message)
	});
	return /* @__PURE__ */ L(o, {
		open: !0,
		onOpenChange: (e) => !e && n(),
		title: `Change ${e.name}`,
		size: "lg",
		footer: /* @__PURE__ */ R(I, { children: [/* @__PURE__ */ L(t, {
			variant: "ghost",
			onClick: n,
			children: "Cancel"
		}), /* @__PURE__ */ L(t, {
			variant: "primary",
			loading: s.isPending,
			onClick: () => s.mutate(),
			children: "Save"
		})] }),
		children: /* @__PURE__ */ L("div", {
			className: "space-y-5",
			children: /* @__PURE__ */ L($, {
				...i,
				set: (e) => a({
					...i,
					...e
				})
			})
		})
	});
}
var et = D({
	routes: [{
		path: "",
		Component: function() {
			let [e, n] = N("entries"), [r, i] = N(!1), { data: a } = j({
				queryKey: [
					"blacklist",
					"entries",
					"active",
					"",
					""
				],
				queryFn: () => w.get(`${q}/entries`)
			}), { data: o } = j({
				queryKey: [
					"blacklist",
					"matches",
					"open"
				],
				queryFn: () => w.get(`${q}/matches?status=open`)
			});
			return /* @__PURE__ */ R(I, { children: [
				/* @__PURE__ */ L(d, {
					title: "Blacklist",
					icon: /* @__PURE__ */ L(B, {}),
					description: "Characters, corporations and alliances you don't want. Whoever can see this list is warned when one of them links a character or applies.",
					actions: a?.can_manage && /* @__PURE__ */ R(t, {
						variant: "primary",
						onClick: () => i(!0),
						children: [/* @__PURE__ */ L(V, {}), " Add"]
					})
				}),
				/* @__PURE__ */ R(y, {
					value: e,
					onValueChange: n,
					variant: "pills",
					className: "space-y-4",
					items: [
						{
							value: "entries",
							label: "Entries"
						},
						{
							value: "warnings",
							label: "Warnings",
							count: o?.counts.open
						},
						{
							value: "check",
							label: "Check a name"
						}
					],
					children: [
						/* @__PURE__ */ L(_, {
							value: "entries",
							children: /* @__PURE__ */ L(se, {})
						}),
						/* @__PURE__ */ L(_, {
							value: "warnings",
							children: /* @__PURE__ */ L(ce, {})
						}),
						/* @__PURE__ */ L(_, {
							value: "check",
							children: /* @__PURE__ */ L(le, {})
						})
					]
				}),
				r && /* @__PURE__ */ L(ue, { onClose: () => i(!1) })
			] });
		}
	}, {
		path: "entries/:id",
		Component: function() {
			let { id: o } = te(), s = M(), l = F(), u = Q(), f = [
				"blacklist",
				"entry",
				o
			], { data: p, isLoading: m, error: g } = j({
				queryKey: f,
				queryFn: () => w.get(`${q}/entries/${o}`)
			}), [_, v] = N(!1), [y, b] = N(!1), [S, C] = N(""), D = A({
				mutationFn: () => w.post(`${q}/entries/${o}/notes`, { text: S }),
				onSuccess: (e) => {
					s.setQueryData(f, {
						...e,
						can_manage: p?.can_manage
					}), C("");
				},
				onError: (e) => k.error(e.message)
			});
			return g ? /* @__PURE__ */ L(c, {
				icon: /* @__PURE__ */ L(B, {}),
				title: "Not on the blacklist",
				action: /* @__PURE__ */ L(P, {
					to: "/p/blacklist",
					children: /* @__PURE__ */ L(t, { children: "Back to the blacklist" })
				})
			}) : m || !p ? /* @__PURE__ */ L(h, { className: "h-96" }) : /* @__PURE__ */ R(I, { children: [
				/* @__PURE__ */ R(P, {
					to: "/p/blacklist",
					className: "mb-4 inline-flex items-center gap-1.5 text-sm text-muted hover:text-text",
					children: [/* @__PURE__ */ L(ne, {}), " Blacklist"]
				}),
				/* @__PURE__ */ L(d, {
					eyebrow: J[p.kind],
					title: p.name,
					icon: /* @__PURE__ */ L("img", {
						src: p.image,
						alt: "",
						className: "size-full object-cover"
					}),
					description: `Added ${T(p.created_at)}${p.added_by ? ` by ${p.added_by}` : ""}${p.expires_at ? ` · ${p.expired ? "expired" : "expires"} ${E(p.expires_at)}` : ""}`,
					actions: /* @__PURE__ */ R("div", {
						className: "flex flex-wrap items-center gap-2",
						children: [
							/* @__PURE__ */ L(Y, { severity: p.severity }),
							p.expired && /* @__PURE__ */ L(e, { children: "Expired" }),
							p.can_manage && /* @__PURE__ */ R(I, { children: [/* @__PURE__ */ R(t, {
								onClick: () => v(!0),
								children: [/* @__PURE__ */ L(re, {}), " Change"]
							}), /* @__PURE__ */ R(t, {
								variant: "danger",
								onClick: () => b(!0),
								children: [/* @__PURE__ */ L(H, {}), " Remove"]
							})] })
						]
					})
				}),
				/* @__PURE__ */ R("div", {
					className: "grid gap-6 xl:grid-cols-[1fr_420px]",
					children: [/* @__PURE__ */ R("div", {
						className: "space-y-6",
						children: [/* @__PURE__ */ R(n, { children: [/* @__PURE__ */ L(i, { title: "Reason" }), /* @__PURE__ */ L(r, {
							className: "whitespace-pre-wrap text-sm",
							children: p.reason || /* @__PURE__ */ L("span", {
								className: "text-muted",
								children: "No reason given."
							})
						})] }), /* @__PURE__ */ R(n, { children: [/* @__PURE__ */ L(i, {
							title: "Warnings",
							description: "Registered characters this entry covers."
						}), (p.matches ?? []).length === 0 ? /* @__PURE__ */ L(r, {
							className: "text-sm text-muted",
							children: "None of your members' or applicants' characters, so far."
						}) : /* @__PURE__ */ L(Z, {
							items: p.matches,
							onResolve: (e, t) => u.mutate({
								m: e,
								resolved: t
							})
						})] })]
					}), /* @__PURE__ */ R(n, { children: [/* @__PURE__ */ L(i, {
						title: "Notes",
						description: "Shared with everyone who can see the blacklist."
					}), /* @__PURE__ */ R(r, {
						className: "space-y-4",
						children: [
							(p.notes ?? []).length === 0 && /* @__PURE__ */ L("p", {
								className: "text-sm text-muted",
								children: "No notes yet."
							}),
							p.notes?.map((e) => /* @__PURE__ */ R("div", {
								className: "text-sm",
								children: [/* @__PURE__ */ R("div", {
									className: "text-xs text-subtle",
									children: [
										e.author,
										" · ",
										O(e.created_at)
									]
								}), /* @__PURE__ */ L("div", {
									className: "mt-0.5 whitespace-pre-wrap",
									children: e.text
								})]
							}, e.id)),
							/* @__PURE__ */ R("div", {
								className: "space-y-2 border-t border-border pt-4",
								children: [/* @__PURE__ */ L(x, {
									rows: 3,
									value: S,
									onChange: (e) => C(e.target.value),
									placeholder: "Add a note"
								}), /* @__PURE__ */ L(t, {
									size: "sm",
									variant: "primary",
									disabled: !S.trim(),
									loading: D.isPending,
									onClick: () => D.mutate(),
									children: "Add note"
								})]
							})
						]
					})] })]
				}),
				_ && /* @__PURE__ */ L(de, {
					entry: p,
					onClose: () => v(!1)
				}),
				/* @__PURE__ */ L(a, {
					open: y,
					onOpenChange: b,
					title: `Remove ${p.name} from the blacklist?`,
					description: "Its notes and warnings are deleted with it. The removal is kept in the audit log.",
					danger: !0,
					confirmLabel: /* @__PURE__ */ R(I, { children: [/* @__PURE__ */ L(H, {}), " Remove"] }),
					onConfirm: () => w.delete(`${q}/entries/${p.id}`).then(() => {
						s.invalidateQueries({ queryKey: ["blacklist"] }), k.success(`${p.name} removed`), l("/p/blacklist");
					})
				})
			] });
		}
	}],
	widgets: [{
		id: "warnings",
		title: "Blacklist",
		Component: function() {
			let { data: t, isLoading: n } = j({
				queryKey: ["blacklist", "summary"],
				queryFn: () => w.get(`${q}/summary`),
				refetchInterval: 3e5
			});
			return n || !t ? /* @__PURE__ */ L(h, { className: "h-16" }) : /* @__PURE__ */ R(P, {
				to: "/p/blacklist",
				className: "block",
				children: [/* @__PURE__ */ R("div", {
					className: "flex items-end justify-between gap-6",
					children: [/* @__PURE__ */ R("div", { children: [
						/* @__PURE__ */ L("div", {
							className: "text-xs text-muted",
							children: "Open warnings"
						}),
						/* @__PURE__ */ L("div", {
							className: "mt-1 font-mono text-3xl font-semibold tabular-nums",
							children: t.open_matches
						}),
						/* @__PURE__ */ R("div", {
							className: "text-xs text-subtle",
							children: [t.entries, " on the blacklist"]
						})
					] }), t.open_matches > 0 ? /* @__PURE__ */ R(e, {
						tone: "danger",
						children: [/* @__PURE__ */ L(ie, { className: "size-3.5" }), " Look at them"]
					}) : /* @__PURE__ */ L(e, {
						tone: "success",
						children: "All clear"
					})]
				}), t.latest.length > 0 && /* @__PURE__ */ L("ul", {
					className: "mt-3 space-y-1 text-sm",
					children: t.latest.map((e) => /* @__PURE__ */ R("li", {
						className: "truncate",
						children: [
							/* @__PURE__ */ L("span", {
								className: "font-medium",
								children: e.character_name
							}),
							" ",
							/* @__PURE__ */ R("span", {
								className: "text-muted",
								children: [
									"· ",
									e.user,
									" · ",
									e.entry.name
								]
							})
						]
					}, e.id))
				})]
			});
		},
		size: "sm",
		order: 35,
		permission: "blacklist.view_blacklist"
	}]
});
export { et as default };

export const classes = ["!data","!o","---","--------------------------------------------------------------------------------------","----------------------------------------------------------------------------------------------","------------------------------------------------------------------------------------------------","-------------------------------------------------------------------------------------------------","---------------------------------------------------------------------------------------------------","@conduit/sdk","@tanstack/react-query","a","action","actions","active","addNote","added_by","adding","align","all","alliance","alliances","alt","an","and","applicants","applied","applies","are","aria-label","as","at","audit","author","banned","be","blacklist","blacklisted","block","boolean","border","border-b","border-border","border-t","browser","but","by","can","canManage","can_manage","change","changing","character","character_id","character_name","characters","check","checked","children","className","clear","confirmLabel","const","corporation","corporations","count","counts","covers","created_at","current","currentColor","cursor-pointer","cx","cy","d","danger","dashboard","data","date","datetime-local","daylight","dealt","default","deleted","description","disabled","divide-border","divide-y","doesn","don","each","empty","entries","entry","entry_id","error","eve_id","every","everyone","exact","expired","expires","expires_at","expiry","export","eye","eyebrow","few","fill","fleet","flex","flex-1","flex-wrap","font-medium","font-mono","font-normal","font-semibold","footer","for","found_at","from","function","gap-1.5","gap-2","gap-3","gap-6","get","ghost","grid","h-16","h-32","h-40","h-96","hasn","here","hint","hour","hover:text-accent-ink","hover:text-text","icon","icons","id","if","image","import","in","inline","inline-flex","input","interface","is","isLoading","iso","it","items","items-center","items-end","items-start","its","justify-between","keep","kept","key","kind","knows","label","latest","lazy","length","lg","linked","links","list","loading","looked","lookup","m12","m14.5","m21","m21.73","m9.5","manage_blacklist","matches","max-w-md","max-w-sm","mb-4","members","min-w-0","move","mt-0.5","mt-1","mt-3","must","mutationFn","name","names","navigate","never","new","nobody","none","not","note","notes","null","number","object-cover","of","on","onChange","onClick","onClose","onConfirm","onError","onOpenChange","onResolve","onSubmit","onSuccess","onValueChange","one","opacity-60","open","open_matches","options","or","order","other","p-3","p-card","pad","panel","patch","path","people","permission","pills","placeholder","plugin","portrait","post","primary","pt-4","put","px-3","py-2.5","qc","queryFn","queryKey","radio","re","react","react-router","read","reason","reasons","refetchInterval","registered","removal","removed","resolve","resolved","resolved_at","resolved_by","rest","return","right","round","rounded","rounded-full","rounded-lg","routes","rows","run","runs","s","save","saving","see","set","setAdding","setEditing","setForm","setKind","setNote","setPicked","setQ","setRemoving","setStatus","setTab","severity","shrink-0","side","site","size","size-3.5","size-4","size-8","size-full","sm","so","someone","source","space-y-1","space-y-2","space-y-4","space-y-5","space-y-6","src","status","straight","string","stroke","strokeLinecap","strokeLinejoin","strokeWidth","style","submit","success","summary","t","tabular-nums","text","text-3xl","text-accent-ink","text-muted","text-sm","text-subtle","text-success-fg","text-xs","that","the","their","them","they","this","time","title","to","toLocal","tone","truncate","type","updated_at","useParams","useQueryClient","useState","used","user","user_id","v","value","variant","viewBox","view_blacklist","void","w-44","w-60","w-64","warned","warning","warnings","watch","when","whitespace-pre-wrap","who","widgets","with","xl:grid-cols-[1fr_420px]","xs","yet","you","your","zone"];
