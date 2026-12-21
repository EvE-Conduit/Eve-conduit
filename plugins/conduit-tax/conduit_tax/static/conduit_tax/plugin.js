import { Alert as e, Avatar as t, Badge as n, BarChart as r, Button as i, Card as a, CardBody as o, CardHeader as s, ConfirmDialog as c, Dialog as l, EmptyState as u, Field as d, Input as f, PageHeader as p, Select as m, Skeleton as h, StatCard as g, Switch as _, THead as v, TabPanel as y, Table as b, Tabs as ee, Td as x, Textarea as S, Th as C, Tr as w, api as T, date as E, definePlugin as D, isk as O, toast as k, useHasPerm as A } from "@conduit/sdk";
import { useMutation as j, useQuery as M, useQueryClient as N } from "@tanstack/react-query";
import { Fragment as P, useState as F } from "react";
import { Link as I } from "react-router";
import { Fragment as L, jsx as R, jsxs as z } from "react/jsx-runtime";
// src/icons.tsx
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
		/* @__PURE__ */ R("path", { d: "M10 18v-7" }),
		/* @__PURE__ */ R("path", { d: "M11.12 2.198a2 2 0 0 1 1.76.006l7.866 3.847c.476.233.31.949-.22.949H3.474c-.53 0-.695-.716-.22-.949z" }),
		/* @__PURE__ */ R("path", { d: "M14 18v-7" }),
		/* @__PURE__ */ R("path", { d: "M18 18v-7" }),
		/* @__PURE__ */ R("path", { d: "M3 22h18" }),
		/* @__PURE__ */ R("path", { d: "M6 18v-7" })
	]
}), H = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [
		/* @__PURE__ */ R("path", { d: "M12 15V3" }),
		/* @__PURE__ */ R("path", { d: "M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" }),
		/* @__PURE__ */ R("path", { d: "m7 10 5 5 5-5" })
	]
}), te = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [
		/* @__PURE__ */ R("path", { d: "M20 7h-9" }),
		/* @__PURE__ */ R("path", { d: "M14 17H5" }),
		/* @__PURE__ */ R("circle", {
			cx: "17",
			cy: "17",
			r: "3"
		}),
		/* @__PURE__ */ R("circle", {
			cx: "7",
			cy: "7",
			r: "3"
		})
	]
}), U = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [/* @__PURE__ */ R("rect", {
		width: "18",
		height: "11",
		x: "3",
		y: "11",
		rx: "2",
		ry: "2"
	}), /* @__PURE__ */ R("path", { d: "M7 11V7a5 5 0 0 1 10 0v4" })]
}), W = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [/* @__PURE__ */ R("rect", {
		width: "18",
		height: "11",
		x: "3",
		y: "11",
		rx: "2",
		ry: "2"
	}), /* @__PURE__ */ R("path", { d: "M7 11V7a5 5 0 0 1 9.9-1" })]
}), G = ({ open: e, className: t = "size-4" }) => /* @__PURE__ */ R(B, {
	className: `${t} transition-transform ${e ? "rotate-90" : ""}`,
	children: /* @__PURE__ */ R("path", { d: "m9 18 6-6-6-6" })
}), K = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [
		/* @__PURE__ */ R("circle", {
			cx: "8",
			cy: "8",
			r: "6"
		}),
		/* @__PURE__ */ R("path", { d: "M18.09 10.37A6 6 0 1 1 10.34 18" }),
		/* @__PURE__ */ R("path", { d: "M7 6h1v4" }),
		/* @__PURE__ */ R("path", { d: "m16.71 13.88.7.71-2.82 2.82" })
	]
}), ne = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [/* @__PURE__ */ R("path", { d: "M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2" }), /* @__PURE__ */ R("circle", {
		cx: "12",
		cy: "7",
		r: "4"
	})]
}), re = (e) => /* @__PURE__ */ z(B, {
	...e,
	children: [
		/* @__PURE__ */ R("path", { d: "M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8" }),
		/* @__PURE__ */ R("path", { d: "M21 3v5h-5" }),
		/* @__PURE__ */ R("path", { d: "M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16" }),
		/* @__PURE__ */ R("path", { d: "M8 16H3v5" })
	]
}), q = "/api/p/tax";
function J() {
	return M({
		queryKey: ["tax", "months"],
		queryFn: () => T.get(`${q}/months`)
	});
}
function Y({ value: e, onChange: t }) {
	let { data: n } = J(), r = (n?.months ?? [{
		month: e,
		label: e,
		closed: !1
	}]).map((e) => ({
		value: e.month,
		label: `${e.label}${e.closed ? " · closed" : e.month === n?.current ? " · so far" : ""}`
	}));
	return /* @__PURE__ */ R(m, {
		value: e,
		onChange: (e) => t(e.target.value),
		options: r,
		"aria-label": "Month",
		className: "w-56"
	});
}
function X() {
	let { data: e } = J(), [t, n] = F(null);
	return [t ?? e?.current ?? "", n];
}
function Z() {
	let t = N(), n = A("tax.manage_ledger"), [l, d] = X(), [f, m] = F(!1), [_, S] = F(null), D = [
		"tax",
		"ledger",
		l
	], { data: P, isLoading: B } = M({
		queryKey: D,
		queryFn: () => T.get(`${q}/ledger?month=${l}`),
		enabled: !!l
	}), G = (e) => {
		t.setQueryData(D, e), t.invalidateQueries({ queryKey: ["tax", "months"] });
	}, K = j({
		mutationFn: () => T.post(`${q}/months/${l}/close`),
		onSuccess: (e) => {
			G(e), k.success(`${e.label} closed; members have been told what they owe`);
		},
		onError: (e) => k.error(e.message)
	}), J = j({
		mutationFn: () => T.post(`${q}/months/${l}/reopen`),
		onSuccess: (e) => {
			G(e), k.success(`${e.label} reopened`);
		},
		onError: (e) => k.error(e.message)
	}), Z = j({
		mutationFn: ({ id: e, paid: t }) => T.post(`${q}/invoices/${e}`, { paid: t }),
		onSuccess: () => t.invalidateQueries({ queryKey: D }),
		onError: (e) => k.error(e.message)
	}), Q = j({
		mutationFn: () => T.post(`${q}/payments/match`),
		onSuccess: (e) => {
			t.invalidateQueries({ queryKey: ["tax"] }), k.success(e.found ? `Found payments from ${e.found} member${e.found === 1 ? "" : "s"}` : "No new payments");
		},
		onError: (e) => k.error(e.message)
	});
	return /* @__PURE__ */ z(L, { children: [
		/* @__PURE__ */ R(p, {
			eyebrow: "Corp tax",
			title: "Ledger",
			icon: /* @__PURE__ */ R(V, {}),
			description: "The tax your corporations took from each member's bounties, ESS payouts and missions, and what they owe on top.",
			actions: /* @__PURE__ */ z("div", {
				className: "flex flex-wrap items-center gap-2",
				children: [
					/* @__PURE__ */ R(Y, {
						value: l,
						onChange: d
					}),
					/* @__PURE__ */ R(I, {
						to: "/p/tax/me",
						children: /* @__PURE__ */ z(i, {
							variant: "ghost",
							children: [/* @__PURE__ */ R(ne, {}), " Mine"]
						})
					}),
					/* @__PURE__ */ R("a", {
						href: `${q}/ledger.csv?month=${l}`,
						download: !0,
						children: /* @__PURE__ */ z(i, {
							variant: "ghost",
							children: [/* @__PURE__ */ R(H, {}), " CSV"]
						})
					}),
					n && /* @__PURE__ */ z(i, {
						variant: "ghost",
						loading: Q.isPending,
						onClick: () => Q.mutate(),
						children: [/* @__PURE__ */ R(re, {}), " Check payments"]
					}),
					n && /* @__PURE__ */ z(i, {
						onClick: () => m(!0),
						children: [/* @__PURE__ */ R(te, {}), " Settings"]
					})
				]
			})
		}),
		B || !P ? /* @__PURE__ */ R("div", {
			className: "grid gap-4 sm:grid-cols-4",
			children: [
				0,
				1,
				2,
				3
			].map((e) => /* @__PURE__ */ R(h, { className: "h-28" }, e))
		}) : /* @__PURE__ */ z("div", {
			className: "space-y-6",
			children: [
				/* @__PURE__ */ R(ie, {
					data: P,
					canManage: n,
					onClose: () => S("close"),
					onReopen: () => S("reopen")
				}),
				/* @__PURE__ */ z("div", {
					className: "grid gap-4 sm:grid-cols-2 xl:grid-cols-4",
					children: [
						/* @__PURE__ */ R(g, {
							label: "Corporation took",
							value: O(P.totals.collected),
							mono: !0,
							hint: P.totals.earned > 0 ? `of ≈ ${O(P.totals.earned)} earned` : "in-game tax"
						}),
						/* @__PURE__ */ R(g, {
							label: `Owed · ${P.rate}%`,
							value: O(P.totals.tax),
							mono: !0,
							hint: `${P.totals.members} member${P.totals.members === 1 ? "" : "s"}`
						}),
						/* @__PURE__ */ R(g, {
							label: "Paid",
							value: P.closed ? O(P.totals.paid) : "—",
							mono: !0,
							tone: P.closed && P.totals.paid >= P.totals.tax ? "success" : void 0,
							hint: P.closed ? `${Math.round(P.totals.paid / Math.max(P.totals.tax, 1) * 100)}% of what's owed` : "once the month is closed"
						}),
						/* @__PURE__ */ R(g, {
							label: "Unregistered characters",
							value: O(P.totals.unregistered_collected),
							mono: !0,
							tone: P.totals.unregistered_collected > 0 ? "warning" : void 0,
							hint: "taxed from characters nobody registered"
						})
					]
				}),
				!!P.removed_characters?.length && /* @__PURE__ */ z(e, {
					tone: "warning",
					title: "Some taxed characters weren't on their current account all month",
					children: [
						"The tax on what they earned while they weren't on their current owner's account is on nobody's bill",
						P.closed ? "" : " when this month is closed",
						". Settle it with whoever had them:",
						/* @__PURE__ */ R("ul", {
							className: "mt-1 list-disc pl-5",
							children: P.removed_characters.map((e) => /* @__PURE__ */ z("li", { children: [
								/* @__PURE__ */ R("span", {
									className: "font-medium",
									children: e.name
								}),
								": ",
								O(e.collected),
								" taken by the corporation",
								e.removed_at ? /* @__PURE__ */ z(L, { children: [
									"; ",
									e.sold ? "sold and removed" : "removed",
									" ",
									E(e.removed_at)
								] }) : null,
								e.previous_owner ? /* @__PURE__ */ z(L, { children: [
									" from ",
									/* @__PURE__ */ R("span", {
										className: "font-medium",
										children: e.previous_owner.name
									}),
									"'s account"
								] }) : null,
								e.added_at && e.owner ? /* @__PURE__ */ z(L, { children: [
									"; added to ",
									/* @__PURE__ */ R("span", {
										className: "font-medium",
										children: e.owner.name
									}),
									"'s account ",
									E(e.added_at)
								] }) : null
							] }, e.character_id))
						})
					]
				}),
				/* @__PURE__ */ z(a, { children: [/* @__PURE__ */ R(s, {
					title: "Tax per day",
					description: `What the corporations took each day in ${P.label}`
				}), /* @__PURE__ */ R(o, { children: P.series.some((e) => e.value > 0) ? /* @__PURE__ */ R(r, {
					data: P.series,
					format: (e) => O(e),
					label: "Tax"
				}) : /* @__PURE__ */ R("p", {
					className: "text-sm text-muted",
					children: "No tax yet this month."
				}) })] }),
				/* @__PURE__ */ z(ee, {
					variant: "pills",
					className: "space-y-4",
					items: [{
						value: "members",
						label: "Members",
						count: P.members.length
					}, {
						value: "kinds",
						label: "By kind",
						count: P.kinds.length
					}],
					children: [/* @__PURE__ */ R(y, {
						value: "members",
						children: /* @__PURE__ */ R(ae, {
							data: P,
							canManage: n,
							onPaid: (e, t) => Z.mutate({
								id: e,
								paid: t
							})
						})
					}), /* @__PURE__ */ R(y, {
						value: "kinds",
						children: /* @__PURE__ */ R(a, { children: P.kinds.length === 0 ? /* @__PURE__ */ R(u, {
							icon: /* @__PURE__ */ R(V, {}),
							title: "No tax this month"
						}) : /* @__PURE__ */ z(b, { children: [/* @__PURE__ */ R(v, { children: /* @__PURE__ */ z("tr", { children: [/* @__PURE__ */ R(C, { children: "Kind" }), /* @__PURE__ */ R(C, {
							align: "right",
							children: "Corporation took"
						})] }) }), /* @__PURE__ */ R("tbody", { children: P.kinds.map((e) => /* @__PURE__ */ z(w, { children: [/* @__PURE__ */ R(x, { children: e.label }), /* @__PURE__ */ R(x, {
							numeric: !0,
							children: O(e.collected)
						})] }, e.ref_type)) })] }) })
					})]
				})
			]
		}),
		f && /* @__PURE__ */ R(oe, { onClose: () => m(!1) }),
		/* @__PURE__ */ R(c, {
			open: _ === "close",
			onOpenChange: (e) => !e && S(null),
			title: `Close ${P?.label ?? "this month"}?`,
			description: `The ${P?.rate ?? ""}% rate is fixed as it is now, and each member is told what they owe. You can reopen it while nobody has paid.`,
			confirmLabel: /* @__PURE__ */ z(L, { children: [/* @__PURE__ */ R(U, {}), " Close month"] }),
			onConfirm: () => K.mutateAsync()
		}),
		/* @__PURE__ */ R(c, {
			open: _ === "reopen",
			onOpenChange: (e) => !e && S(null),
			title: `Reopen ${P?.label ?? "this month"}?`,
			description: "What members owe for the month is deleted until you close it again.",
			danger: !0,
			confirmLabel: /* @__PURE__ */ z(L, { children: [/* @__PURE__ */ R(W, {}), " Reopen"] }),
			onConfirm: () => J.mutateAsync()
		})
	] });
}
function ie({ data: t, canManage: n, onClose: r, onReopen: a }) {
	return t.closed ? /* @__PURE__ */ z(e, {
		tone: "success",
		title: `${t.label} is closed`,
		action: n ? /* @__PURE__ */ z(i, {
			size: "sm",
			variant: "ghost",
			onClick: a,
			children: [/* @__PURE__ */ R(W, {}), " Reopen"]
		}) : void 0,
		children: [
			"Closed ",
			t.closed_at ? E(t.closed_at) : "",
			" at ",
			t.rate,
			"%."
		]
	}) : t.can_close ? /* @__PURE__ */ R(e, {
		tone: "warning",
		title: `${t.label} is over and still open`,
		action: n ? /* @__PURE__ */ z(i, {
			size: "sm",
			variant: "primary",
			onClick: r,
			children: [/* @__PURE__ */ R(U, {}), " Close month"]
		}) : void 0,
		children: "Closing it fixes the rate and tells members what they owe."
	}) : /* @__PURE__ */ R(e, {
		tone: "info",
		title: `${t.label} so far`,
		children: "Once the month is over it can be closed and members are told what they owe."
	});
}
function ae({ data: e, canManage: r, onPaid: i }) {
	let [o, s] = F(/* @__PURE__ */ new Set()), c = (e) => s((t) => {
		let n = new Set(t);
		return n.has(e) ? n.delete(e) : n.add(e), n;
	});
	return e.members.length === 0 ? /* @__PURE__ */ R(a, { children: /* @__PURE__ */ R(u, {
		icon: /* @__PURE__ */ R(V, {}),
		title: `No tax in ${e.label}`,
		description: "Tax shows up once a director or accountant's login has synced the corporation's wallets."
	}) }) : /* @__PURE__ */ R(a, { children: /* @__PURE__ */ z(b, { children: [/* @__PURE__ */ R(v, { children: /* @__PURE__ */ z("tr", { children: [
		/* @__PURE__ */ R(C, { children: "Member" }),
		/* @__PURE__ */ R(C, {
			align: "right",
			children: "Earned (est.)"
		}),
		/* @__PURE__ */ R(C, {
			align: "right",
			children: "Corporation took"
		}),
		/* @__PURE__ */ R(C, {
			align: "right",
			children: "Owed"
		}),
		/* @__PURE__ */ R(C, {
			align: "right",
			children: e.closed ? "Paid" : ""
		})
	] }) }), /* @__PURE__ */ R("tbody", { children: e.members.map((e) => /* @__PURE__ */ z(P, { children: [/* @__PURE__ */ z(w, {
		interactive: !0,
		onClick: () => c(e.key),
		children: [
			/* @__PURE__ */ R(x, { children: /* @__PURE__ */ z("div", {
				className: "flex items-center gap-3",
				children: [
					/* @__PURE__ */ R(G, {
						open: o.has(e.key),
						className: "size-4 text-subtle"
					}),
					/* @__PURE__ */ R(t, {
						src: e.portrait,
						name: e.name,
						size: "sm"
					}),
					/* @__PURE__ */ z("div", {
						className: "min-w-0",
						children: [/* @__PURE__ */ z("div", {
							className: "flex items-center gap-2",
							children: [
								/* @__PURE__ */ R("span", {
									className: "truncate font-medium",
									children: e.name
								}),
								!e.registered && /* @__PURE__ */ R(n, {
									tone: "warning",
									children: "not registered"
								}),
								e.partial && /* @__PURE__ */ R("span", {
									title: "Also taxed in corporations whose wallets you can't see; the bill covers those too, so it isn't shown",
									children: /* @__PURE__ */ R(n, {
										tone: "info",
										children: "part only"
									})
								})
							]
						}), /* @__PURE__ */ z("div", {
							className: "text-xs text-subtle",
							children: [
								e.characters.length,
								" character",
								e.characters.length === 1 ? "" : "s"
							]
						})]
					})
				]
			}) }),
			/* @__PURE__ */ R(x, {
				numeric: !0,
				className: "text-muted",
				children: e.earned > 0 ? O(e.earned) : "—"
			}),
			/* @__PURE__ */ R(x, {
				numeric: !0,
				children: O(e.collected)
			}),
			/* @__PURE__ */ R(x, {
				numeric: !0,
				className: e.registered ? "" : "text-subtle",
				children: e.registered ? O(e.tax) : "—"
			}),
			/* @__PURE__ */ R(x, {
				align: "right",
				onClick: (e) => e.stopPropagation(),
				children: e.invoice ? r ? /* @__PURE__ */ z("label", {
					className: "inline-flex items-center gap-2 text-xs text-muted",
					children: [e.invoice.paid ? e.invoice.paid_from_wallet ? "Paid (wallet)" : "Paid" : "Unpaid", /* @__PURE__ */ R(_, {
						checked: e.invoice.paid,
						onCheckedChange: (t) => i(e.invoice.id, t),
						"aria-label": `${e.name} has paid`
					})]
				}) : /* @__PURE__ */ R(n, {
					tone: e.invoice.paid ? "success" : "warning",
					children: e.invoice.paid ? "Paid" : "Unpaid"
				}) : null
			})
		]
	}), o.has(e.key) && e.characters.map((t) => /* @__PURE__ */ z(w, {
		className: "bg-bg/40",
		children: [
			/* @__PURE__ */ R(x, {
				className: "pl-16 text-muted",
				children: t.name
			}),
			/* @__PURE__ */ R(x, {
				numeric: !0,
				className: "text-muted",
				children: t.earned > 0 ? O(t.earned) : "—"
			}),
			/* @__PURE__ */ R(x, {
				numeric: !0,
				className: "text-muted",
				children: O(t.collected)
			}),
			/* @__PURE__ */ R(x, {}),
			/* @__PURE__ */ R(x, {})
		]
	}, `${e.key}-${t.id}`))] }, e.key)) })] }) });
}
function oe({ onClose: e }) {
	let t = N(), { data: n } = M({
		queryKey: ["tax", "settings"],
		queryFn: () => T.get(`${q}/settings`)
	}), [r, a] = F(null), o = r ?? n ?? null, s = j({
		mutationFn: (e) => T.put(`${q}/settings`, e),
		onSuccess: (n) => {
			t.setQueryData(["tax", "settings"], n), t.invalidateQueries({ queryKey: ["tax"] }), k.success("Saved"), e();
		},
		onError: (e) => k.error(e.message)
	}), c = (e) => o && a({
		...o,
		...e
	});
	return /* @__PURE__ */ R(l, {
		open: !0,
		onOpenChange: (t) => !t && e(),
		title: "Corp tax settings",
		description: "Apply to open months. Closed months keep the rate they were closed with.",
		size: "lg",
		footer: /* @__PURE__ */ z(L, { children: [/* @__PURE__ */ R(i, {
			variant: "ghost",
			onClick: e,
			children: "Cancel"
		}), /* @__PURE__ */ R(i, {
			variant: "primary",
			disabled: !o,
			loading: s.isPending,
			onClick: () => o && s.mutate(o),
			children: "Save"
		})] }),
		children: o ? /* @__PURE__ */ z("div", {
			className: "space-y-5",
			children: [
				/* @__PURE__ */ z("div", {
					className: "grid gap-4 sm:grid-cols-2",
					children: [/* @__PURE__ */ R(d, {
						label: "Extra tax (% of what the corporation took)",
						hint: "100 means members pay the same again. 0 keeps the ledger without billing.",
						children: /* @__PURE__ */ R("div", { children: /* @__PURE__ */ R(f, {
							type: "number",
							min: 0,
							max: 1e3,
							step: 5,
							value: o.rate,
							onChange: (e) => c({ rate: Number(e.target.value) }),
							className: "w-32 font-mono"
						}) })
					}), /* @__PURE__ */ R(d, {
						label: "Smallest bill (ISK)",
						hint: "Smaller amounts aren't billed.",
						children: /* @__PURE__ */ R("div", { children: /* @__PURE__ */ R(f, {
							type: "number",
							min: 0,
							step: 1e6,
							value: o.minimum,
							onChange: (e) => c({ minimum: Number(e.target.value) }),
							className: "w-44 font-mono"
						}) })
					})]
				}),
				/* @__PURE__ */ R(d, {
					label: "How to pay",
					hint: "Shown to members with what they owe, and sent with the monthly notification.",
					children: /* @__PURE__ */ R(S, {
						rows: 3,
						value: o.payment_instructions,
						placeholder: "Give the ISK to Holding Corp with the reason on your bill.",
						onChange: (e) => c({ payment_instructions: e.target.value })
					})
				}),
				/* @__PURE__ */ z("div", {
					className: "grid gap-4 sm:grid-cols-2",
					children: [/* @__PURE__ */ R(d, {
						label: "Payment word",
						hint: "Donations to a tax corporation whose reason contains this settle bills by themselves. Empty switches it off.",
						children: /* @__PURE__ */ R("div", { children: /* @__PURE__ */ R(f, {
							value: o.payment_reason,
							maxLength: 40,
							onChange: (e) => c({ payment_reason: e.target.value }),
							className: "w-40 font-mono"
						}) })
					}), /* @__PURE__ */ R(d, {
						label: "Remind every (days)",
						hint: "Members with unpaid bills are reminded this often. 0 never.",
						children: /* @__PURE__ */ R("div", { children: /* @__PURE__ */ R(f, {
							type: "number",
							min: 0,
							max: 365,
							value: o.reminder_days,
							onChange: (e) => c({ reminder_days: Number(e.target.value) }),
							className: "w-32 font-mono"
						}) })
					})]
				}),
				/* @__PURE__ */ z("div", { children: [/* @__PURE__ */ R("div", {
					className: "mb-1 text-[13px] font-medium",
					children: "What counts"
				}), /* @__PURE__ */ R("div", {
					className: "divide-y divide-border rounded-lg border border-border",
					children: o.available_ref_types.map((e) => /* @__PURE__ */ z("label", {
						className: "flex cursor-pointer items-center justify-between gap-3 px-3 py-2.5 text-sm",
						children: [/* @__PURE__ */ R("span", { children: e.label }), /* @__PURE__ */ R(_, {
							checked: o.ref_types.includes(e.value),
							onCheckedChange: (t) => c({ ref_types: t ? [...o.ref_types, e.value] : o.ref_types.filter((t) => t !== e.value) })
						})]
					}, e.value))
				})] }),
				/* @__PURE__ */ z("div", { children: [
					/* @__PURE__ */ R("div", {
						className: "mb-1 text-[13px] font-medium",
						children: "Corporations"
					}),
					/* @__PURE__ */ R("p", {
						className: "mb-3 text-xs text-muted",
						children: "Whose wallets count. None ticked means all of them."
					}),
					o.available_corporations.length === 0 ? /* @__PURE__ */ R("p", {
						className: "text-sm text-subtle",
						children: "No corporation has synced its wallets yet."
					}) : /* @__PURE__ */ R("div", {
						className: "divide-y divide-border rounded-lg border border-border",
						children: o.available_corporations.map((e) => /* @__PURE__ */ z("label", {
							className: "flex cursor-pointer items-center justify-between gap-3 px-3 py-2.5 text-sm",
							children: [/* @__PURE__ */ z("span", { children: [
								e.name,
								" ",
								/* @__PURE__ */ z("span", {
									className: "text-subtle",
									children: [
										"[",
										e.ticker,
										"]"
									]
								})
							] }), /* @__PURE__ */ R(_, {
								checked: o.corporations.includes(e.id),
								onCheckedChange: (t) => c({ corporations: t ? [...o.corporations, e.id] : o.corporations.filter((t) => t !== e.id) })
							})]
						}, e.id))
					})
				] })
			]
		}) : /* @__PURE__ */ R(h, { className: "h-40" })
	});
}
function Q(e) {
	return M({
		queryKey: [
			"tax",
			"me",
			e
		],
		queryFn: () => T.get(`${q}/me?month=${e}`),
		enabled: e !== void 0
	});
}
function $() {
	let t = A("tax.view_ledger"), [r, c] = X(), { data: l, isLoading: d } = Q(r), f = l?.ledger.members[0], m = l?.invoices.filter((e) => !e.paid) ?? [];
	return /* @__PURE__ */ z(L, { children: [/* @__PURE__ */ R(p, {
		eyebrow: "Corp tax",
		title: "My tax",
		icon: /* @__PURE__ */ R(V, {}),
		description: "The tax your corporation took from your characters' bounties, ESS payouts and missions, and what you owe on top.",
		actions: /* @__PURE__ */ z("div", {
			className: "flex items-center gap-2",
			children: [/* @__PURE__ */ R(Y, {
				value: r,
				onChange: c
			}), t && /* @__PURE__ */ R(I, {
				to: "/p/tax",
				children: /* @__PURE__ */ R(i, {
					variant: "ghost",
					children: "Full ledger"
				})
			})]
		})
	}), d || !l ? /* @__PURE__ */ R(h, { className: "h-48" }) : /* @__PURE__ */ z("div", {
		className: "space-y-6",
		children: [
			l.outstanding > 0 && /* @__PURE__ */ z(e, {
				tone: "warning",
				icon: /* @__PURE__ */ R(K, {}),
				title: `You owe ${O(l.outstanding, { full: !0 })} in corp tax`,
				children: [l.payment_instructions || "Ask your corporation's leadership how to pay.", l.payment_reason && m.length > 0 && /* @__PURE__ */ z(L, { children: [
					" Put ",
					/* @__PURE__ */ R("span", {
						className: "font-mono",
						children: m.map((e) => e.reference).join(", ")
					}),
					" in the reason and it's marked paid by itself within a day."
				] })]
			}),
			/* @__PURE__ */ z("div", {
				className: "grid gap-4 sm:grid-cols-3",
				children: [
					/* @__PURE__ */ R(g, {
						label: `Corporation took in ${l.ledger.label}`,
						value: O(f?.collected ?? 0),
						mono: !0,
						hint: f && f.earned > 0 ? `of ≈ ${O(f.earned)} earned` : "in-game tax"
					}),
					/* @__PURE__ */ R(g, {
						label: `Owed · ${l.ledger.rate}%`,
						value: O(f?.tax ?? 0),
						mono: !0,
						hint: l.ledger.closed ? f?.invoice?.paid ? "paid" : f?.invoice ? "not paid yet" : "nothing owed" : "estimate until the month is closed",
						tone: f?.invoice && !f.invoice.paid ? "warning" : void 0
					}),
					/* @__PURE__ */ R(g, {
						label: "Characters",
						value: f?.characters.length ?? 0,
						hint: "taxed this month"
					})
				]
			}),
			/* @__PURE__ */ z("div", {
				className: "grid gap-6 xl:grid-cols-[1fr_380px]",
				children: [/* @__PURE__ */ z(a, { children: [/* @__PURE__ */ R(s, { title: "By character" }), f ? /* @__PURE__ */ z(b, { children: [/* @__PURE__ */ R(v, { children: /* @__PURE__ */ z("tr", { children: [
					/* @__PURE__ */ R(C, { children: "Character" }),
					/* @__PURE__ */ R(C, {
						align: "right",
						children: "Earned (est.)"
					}),
					/* @__PURE__ */ R(C, {
						align: "right",
						children: "Corporation took"
					})
				] }) }), /* @__PURE__ */ R("tbody", { children: f.characters.map((e) => /* @__PURE__ */ z(w, { children: [
					/* @__PURE__ */ R(x, { children: e.name }),
					/* @__PURE__ */ R(x, {
						numeric: !0,
						className: "text-muted",
						children: e.earned > 0 ? O(e.earned) : "—"
					}),
					/* @__PURE__ */ R(x, {
						numeric: !0,
						children: O(e.collected)
					})
				] }, e.id)) })] }) : /* @__PURE__ */ R(u, {
					icon: /* @__PURE__ */ R(V, {}),
					title: `No tax in ${l.ledger.label}`
				})] }), /* @__PURE__ */ z(a, {
					className: "h-fit",
					children: [/* @__PURE__ */ R(s, { title: "Bills" }), l.invoices.length === 0 ? /* @__PURE__ */ R(o, {
						className: "text-sm text-muted",
						children: "Nothing billed yet."
					}) : /* @__PURE__ */ R("ul", {
						className: "divide-y divide-border",
						children: l.invoices.map((e) => /* @__PURE__ */ z("li", {
							className: "flex items-center justify-between gap-3 px-card py-3 text-sm",
							children: [/* @__PURE__ */ R("span", { children: e.label }), /* @__PURE__ */ z("span", {
								className: "flex items-center gap-3",
								children: [/* @__PURE__ */ R("span", {
									className: "font-mono tabular-nums",
									children: O(e.amount)
								}), /* @__PURE__ */ R(n, {
									tone: e.paid ? "success" : "warning",
									children: e.paid ? "Paid" : "Unpaid"
								})]
							})]
						}, e.id))
					})]
				})]
			})
		]
	})] });
}
var se = D({
	routes: [{
		path: "",
		Component: function() {
			return A("tax.view_ledger") ? /* @__PURE__ */ R(Z, {}) : /* @__PURE__ */ R($, {});
		}
	}, {
		path: "me",
		Component: $
	}],
	widgets: [{
		id: "my-tax",
		title: "Corp tax",
		Component: function() {
			let { data: e, isLoading: t } = Q("");
			if (t) return /* @__PURE__ */ R(h, { className: "h-16" });
			if (!e) return null;
			let r = e.ledger.members[0];
			return /* @__PURE__ */ R(I, {
				to: "/p/tax/me",
				className: "block",
				children: /* @__PURE__ */ z("div", {
					className: "flex items-end justify-between gap-6",
					children: [/* @__PURE__ */ z("div", { children: [
						/* @__PURE__ */ z("div", {
							className: "text-xs text-muted",
							children: ["Corp tax in ", e.ledger.label]
						}),
						/* @__PURE__ */ R("div", {
							className: "mt-1 font-mono text-2xl font-semibold tabular-nums",
							children: O(r?.collected ?? 0)
						}),
						/* @__PURE__ */ z("div", {
							className: "text-xs text-subtle",
							children: [
								"≈ ",
								O(r?.tax ?? 0),
								" owed at ",
								e.ledger.rate,
								"%"
							]
						})
					] }), e.outstanding > 0 ? /* @__PURE__ */ z(n, {
						tone: "warning",
						children: [O(e.outstanding), " owed"]
					}) : /* @__PURE__ */ R(n, {
						tone: "success",
						children: "All paid"
					})]
				})
			});
		},
		size: "sm",
		order: 45
	}]
});
export { se as default };

export const classes = ["!data","!o","---","----------------------------------------------------------------------------","-----------------------------------------------------------------------------------------","------------------------------------------------------------------------------------------","-------------------------------------------------------------------------------------------------","@conduit/sdk","@tanstack/react-query","a","account","accountant","action","actions","added","added_at","align","all","amount","amounts","and","are","aren","aria-label","as","at","available_corporations","available_ref_types","be","been","before","bg-bg/40","bill","billed","bills","block","boolean","border","border-border","but","by","can","canManage","canView","can_close","character","character_id","characters","checked","children","className","close","closed","closed_at","collected","confirmLabel","const","contains","corp","corporation","corporations","count","counts","covers","current","currentColor","cursor-pointer","cx","cy","danger","dashboard","data","date","day","default","deleted","description","director","disabled","divide-border","divide-y","during","each","earned","else","enabled","estimate","every","export","eyebrow","false","far","few","figures","fill","fixed","fixes","flex","flex-wrap","font-medium","font-mono","font-semibold","footer","for","form","format","found","from","full","function","gap-2","gap-3","gap-4","gap-6","get","ghost","grid","h-16","h-28","h-40","h-48","h-fit","had","has","have","height","here","hint","how","href","icon","icons","id","if","import","in","in-game","info","inline","inline-flex","interactive","interface","invoice","invoices","is","isLoading","isn","it","items","items-center","items-end","its","itself","justify-between","keep","keeps","key","kind","kinds","label","leadership","ledger","length","lg","list-disc","loading","login","m16.71","m7","m9","manage_ledger","marked","match","max","maxLength","mb-1","mb-3","me","means","member","members","min","min-w-0","minimum","mono","month","monthly","months","mt-1","mutationFn","my-tax","n","name","new","nobody","none","not","nothing","number","numeric","of","off","on","onChange","onCheckedChange","onClick","onClose","onConfirm","onError","onOpenChange","onPaid","onReopen","onSuccess","once","ones","only","open","options","or","order","outstanding","over","owe","owed","own","owner","p","paid","paid_at","paid_from_wallet","part","partial","patch","path","pay","payment_instructions","payment_reason","payments","payouts","per","pills","pl-16","pl-5","placeholder","portrait","post","previous_owner","primary","put","px-3","px-card","py-2.5","py-3","qc","queryFn","queryKey","rate","react","react-router","reason","ref_type","ref_types","reference","refresh","registered","reminded","reminder_days","removed","removed_at","reopen","reopened","rest","return","right","rotate-90","round","rounded-lg","routes","rows","rx","ry","s","same","save","see","sent","series","set","setConfirm","setForm","setMonth","setOpen","setSettingsOpen","settings","settle","shown","shows","since","site","size","size-4","sm","sm:grid-cols-2","sm:grid-cols-3","sm:grid-cols-4","so","sold","space-y-4","space-y-5","space-y-6","src","step","still","string","stroke","strokeLinecap","strokeLinejoin","strokeWidth","style","success","switches","synced","t","tabular-nums","taken","tax","taxed","tells","text-2xl","text-[13px]","text-muted","text-sm","text-subtle","text-xs","that","the","their","them","they","this","those","ticked","ticker","title","to","toggle","told","tone","took","totals","transition-transform","true","truncate","type","undefined","unpaid","unregistered_collected","until","up","useQueryClient","useState","used","user_id","value","variant","viewBox","view_ledger","viewer","void","w-32","w-40","w-44","w-56","wallets","warning","was","were","weren","what","when","while","whoever","whose","widget","widgets","width","with","within","without","word","x","xl:grid-cols-4","xl:grid-cols-[1fr_380px]","yet","you","your"];
