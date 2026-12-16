"""Soát tay 75 methodId needs_review và 70 cụm contract (16/12/2026), ghi quyết định vào maps/ và qc/.

Bằng chứng: qc/20_method_evidence.json (contract đích nhiều lượt gọi nhất, từ e_tx), qc/20_cluster_rules_in_graph.json
(node của cụm theo quy tắc 09d), qc/20_contract_names.json (tên contract verify, Routescan getsourcecode),
qc/20_etherscan_titles.json (name tag trên Etherscan web).

Nguyên tắc:
  - methodId: nhóm theo hàm VÀ contract đích chiếm đa số lượt gọi. Hàm điều phối chung (execute, multicall) chỉ giữ
    `swap` khi đích chính là router/aggregator DEX; sàn NFT → `nft_ops`; đích không xác định (bot, chưa verify) → `other`.
    Chữ ký trùng selector kiểu vanity (alt_signatures) không đổi nhóm khi contract đích khớp chữ ký chính.
  - cụm: chỉ đặt tên khi interface + tên contract verify cùng chỉ một loại có sẵn trong từ vựng ntype (dex, nft,
    smart_wallet). Không tạo loại mới; không đặt tên cho proxy (loại phụ thuộc implementation), bot, staking, vesting.
    Cụm mẫu lừa đảo (UniswapFrontrunBot, ClaimRewards, SecurityUpdate...) giữ `contract_other`: một loại "drainer"
    theo interface gần như là nhãn, dễ rò rỉ (SOP 9b: không suy loại node từ nhãn phishing).

Đồ thị v1 dựng bằng bản map trước khi soát (hash trong manifest.json, maps_after_stage_c). Áp dụng ở lần dựng sau.
Chạy: .venv/bin/python scripts/20_apply_review.py
"""
import csv, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MG = os.path.join(ROOT, "maps/method_groups.csv")
CC = os.path.join(ROOT, "maps/contract_clusters.csv")
TAG = "manual-1216"

# methodId đổi nhóm: (nhóm mới, lý do)
METHOD_CHANGE = {
    "0x9a1fc3a7": ("nft_ops", "99,8% lượt gọi tới Blur.io: Marketplace (BlurExchange qua ERC1967Proxy)"),
    "0x760f2a0b": ("nft_ops", "100% tới ReservoirV6_0_0/6_0_1, router tổng hợp sàn NFT"),
    "0x84bb1e42": ("nft_ops", "claim của thirdweb DropERC721: thực chất là mint NFT; đích top đều là contract NFT"),
    "0xb089fef4": ("swap", "100% tới 1inch: Labs Resolver (khớp lệnh swap)"),
    "0x75713a08": ("swap", "100% tới Banana Gun: Router 2 (bot giao dịch Telegram)"),
    "0xded9382a": ("deposit_withdraw", "rút thanh khoản tại UniswapV2Router02/SushiSwap; permit chỉ cấp cho router, không phải ủy quyền cho bên thứ ba"),
    "0xcaa5c23f": ("other", "multicall chung; đích là MultiFunctionContract của bot, 1 người gửi mỗi contract, không xác định là DEX"),
    "0xc032dc30": ("other", "execute chung; 4 contract đích chưa verify, không có name tag"),
    "0x16b01148": ("other", "multicall chung; 4 contract đích chưa verify, không có name tag; chữ ký có thể là trùng selector"),
}
# lý do giữ nhóm (các methodId còn lại)
METHOD_KEEP = {
    "0xb6f9de95": "Uniswap V2 Router 2 chiếm 85%; còn lại router bot (Maestro, bản sao UniswapV2Router02)",
    "0x791ac947": "Uniswap V2 Router 2 chiếm 85%",
    "0xfb3bdb41": "Uniswap V2 Router 2 chiếm 95%",
    "0x5c11d795": "Uniswap V2 Router 2 chiếm 95%",
    "0x4a25d94a": "Uniswap V2 Router 2 và bản sao UniswapV2Router02",
    "0x24856bc3": "Uniswap Universal Router chiếm 99,9%",
    "0xac9650d8": "51% NonfungiblePositionManager (quản lý vị thế LP), 25% Uniswap V3 Router/Router 2: vẫn là thao tác DEX, giữ swap",
    "0x3f62192e": "UniswapX ExclusiveDutchOrderReactor (khớp lệnh swap)",
    "0x52bbbe29": "Balancer Vault chiếm 99,8%",
    "0x00000000": "Seaport 1.5 và 1.4 chiếm 95%",
    "0xa0712d68": "mint tới contract NFT/ERC-20; nhóm nft_ops gồm mint theo quy tắc 9a",
    "0x6a627842": "mint tới contract NFT/ERC-20",
    "0x40c10f19": "mint tới contract NFT",
    "0xf6326fb3": "Blast: Deposit chiếm 93%",
    "0x3ccfd60b": "withdraw tới staking/early-adopter (Ether.fi, WSM Staking)",
    "0x8b886bf2": "Manta Pacific bridge",
    "0xf14fcbc8": "ENS ETHRegistrarController",
    "0xf7a16963": "ENS ETHRegistrarController",
    "0x74694a2b": "ENS ETHRegistrarController",
    "0x381b4682": "ApeCoinStaking: nhận thưởng staking",
    "0x20a325d0": "ApeCoinStaking",
    "0x8279e760": "ApeCoinStaking",
    "0xe0347e4f": "ApeCoinStaking",
    "0x3d13f874": "nhận airdrop (BlurAirdrop, Airdrop, WENAirdrop)",
    "0x4e71d92d": "claim() rải rác 1.308 contract",
    "0x379607f5": "claim rải rác 147 contract",
    "0xae0b51df": "claim (LoveClaim, Claimer)",
    "0x6ba4c138": "claim rải rác 108 contract",
    "0xf812b9a4": "gọi contract Hedron (ERC-20); chữ ký trùng selector, không đủ căn cứ đổi nhóm",
    "0xce2e62ff": "bot MEV gọi contract giả interface cặp V2 (MevBot), 6 người gửi",
    "0x49c36c07": "cùng bot MEV như 0xce2e62ff",
    "0x9013ffa2": "bot MEV, 3 người gửi",
    "0x00640061": "dữ liệu gửi tới EOA (inscription), không phải lời gọi hàm",
    "0x7b227022": "dữ liệu JSON '{\"p' gửi tới EOA/ERC-20 (inscription)",
}
UNRESOLVED_KEEP = "chưa tra được chữ ký; đích là contract chưa verify, không có name tag (thường là bot 1–6 người gửi), giữ other"

# cụm được đặt tên: sighash_cluster (8 ký tự đầu) -> (tên, căn cứ)
CLUSTER_NAME = {
    "dc4ccd05": ("dex", "UniswapV3Pool (mọi node đã là dex theo quy tắc 3b)"),
    "b0332be6": ("dex", "PancakeV3Pool (mọi node đã là dex theo quy tắc 3b)"),
    "1e07c78c": ("smart_wallet", "Forwarder (flush/flushTokens): ví nạp tiền chuyển tiếp"),
    "f02bb1ce": ("smart_wallet", "Forwarder (flush): ví nạp tiền chuyển tiếp"),
    "965c3c50": ("smart_wallet", "sweep/sweeperOf/logSweep/tokenFallback: cùng interface UserWallet (ví nạp tiền của sàn)"),
    "f65c9772": ("smart_wallet", "UserWallet (sweep/sweeperOf)"),
    "4dc9de2b": ("smart_wallet", "BitGo WalletSimple (multisig, createForwarder)"),
    "7c4373cb": ("smart_wallet", "DSProxy (ví proxy của Maker/DeFi Saver)"),
    "9e438698": ("smart_wallet", "Sweeper (ví nạp tiền)"),
    "9665d797": ("smart_wallet", "CircleDeposit1 (ví nạp tiền của Circle)"),
    "bafbc3c0": ("nft", "RaribleUserToken (ERC-1155: uri, balanceOfBatch, safeBatchTransferFrom)"),
    "8b84284c": ("smart_wallet", "SmartAccountProxy (đặt tên tự động từ trước)"),
}
SCAM_TEMPLATES = {"2a232b6b", "5f3daaba", "2c1b5820", "57e928f7", "3e2ad2f2", "65eb5306", "1298beba", "6c674f9f",
                  "682ad3da", "0ec9d0b3"}


def main():
    names = json.load(open(os.path.join(ROOT, "qc/20_contract_names.json")))
    ev = {r["method_id"]: r for r in json.load(open(os.path.join(ROOT, "qc/20_method_evidence.json")))}
    rules = json.load(open(os.path.join(ROOT, "qc/20_cluster_rules_in_graph.json")))

    # ---- methodId ----
    rows = list(csv.DictReader(open(MG)))
    fields = list(rows[0].keys())
    review, moved = [], {}
    for r in rows:
        if r["needs_review"] != "true":
            continue
        m = r["method_id"]
        old = r["method_group"]
        if m in METHOD_CHANGE:
            new, why = METHOD_CHANGE[m]
        else:
            new = old
            why = METHOD_KEEP.get(m) or (UNRESOLVED_KEEP if r["source"] == "unresolved" else None)
            assert why, f"thiếu lý do cho {m}"
        e = ev[m]
        top = e["top"][0]
        review.append({"method_id": m, "signature": r["signature"], "group_auto": old, "group_reviewed": new,
                       "changed": old != new, "calls_in_graph": e["calls_in_graph"], "n_dst": e["n_dst"],
                       "top_dst": top["dst"], "top_dst_share": round(int(top["n"]) / int(e["calls_in_graph"]), 3),
                       "top_dst_name": (names.get(top["dst"]) or {}).get("name") or top.get("name") or "",
                       "reason": why})
        if old != new:
            moved[f"call_{old}->call_{new}"] = moved.get(f"call_{old}->call_{new}", 0) + int(e["calls_in_graph"])
        r["method_group"] = new
        r["needs_review"] = "false"
        r["source"] = r["source"] + f"|{TAG}"
    assert len(review) == 75 and not set(METHOD_CHANGE) - {x["method_id"] for x in review}
    with open(MG, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(ROOT, "qc/20_method_review.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(review[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(review)

    # ---- cụm ----
    rule9 = {}
    for x in rules:
        if x["rule"] == "rule9":
            rule9[x["sighash_cluster"]] = rule9.get(x["sighash_cluster"], 0) + int(x["n"])
    crow = list(csv.DictReader(open(CC)))
    cfields = list(crow[0].keys())
    creview, renamed = [], {}
    for r in crow:
        k = r["sighash_cluster"][:8]
        samp = [a.strip().lower() for a in r["sample_addresses"].split(",")[:2]]
        vn = "; ".join(sorted({(names.get(a) or {}).get("name") or "?" for a in samp}))
        if k in CLUSTER_NAME:
            name, why = CLUSTER_NAME[k]
            if not r["cluster_name"]:
                r["cluster_name"] = name
                r["rule"] = f"{TAG}:{why.split(' (')[0]}"
        else:
            name = ""
            if k in SCAM_TEMPLATES:
                why = "mẫu contract lừa đảo; giữ contract_other để không tạo loại gần với nhãn"
            elif "proxy" in vn.lower() or "implementation" in r["selector_names"] or "IMPL" in r["selector_names"]:
                why = "proxy: loại phụ thuộc implementation, không đặt tên theo interface"
            else:
                why = "không khớp loại có sẵn (bot, staking, vesting, presale, contract chưa verify)"
        r["needs_review"] = "false"
        n9 = rule9.get(r["sighash_cluster"], 0)
        if name and k != "8b84284c":  # 8b84284c đã có tên trong v1
            renamed[name] = renamed.get(name, 0) + n9
        creview.append({"sighash_cluster": r["sighash_cluster"], "n_contracts": r["n_contracts"],
                        "rule9_nodes_in_graph": n9, "verified_names": vn, "cluster_name": name, "reason": why})
    with open(CC, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cfields, lineterminator="\n")
        w.writeheader()
        w.writerows(crow)
    with open(os.path.join(ROOT, "qc/20_cluster_review.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(creview[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(creview)

    qc9 = json.load(open(os.path.join(ROOT, "qc/09q_qc_ethhg_main.json")))[0]
    n_call = sum(x["n"] for x in qc9["q9_etype_clean"] if x["etype"].startswith("call_"))
    n_moved = sum(moved.values())
    total_rule9 = sum(rule9.values())
    summary = {
        "methods_reviewed": len(review), "methods_changed": sum(x["changed"] for x in review),
        "edges_changing_etype": n_moved, "share_of_call_edges": round(n_moved / n_call, 4),
        "share_of_clean_edges": round(n_moved / qc9["n_edges_clean"], 5), "moves": moved,
        "clusters_reviewed": len(creview), "clusters_named": sum(1 for x in creview if x["cluster_name"]),
        "nodes_changing_ntype": sum(renamed.values()), "rule9_nodes_in_clusters": total_rule9, "renamed_to": renamed,
        "note": "Đồ thị v1 dựng bằng map trước soát; số liệu là ảnh hưởng nếu dựng lại từ 09d. Cạnh tính trên e_tx (mọi cạnh, gồm rác).",
    }
    json.dump(summary, open(os.path.join(ROOT, "qc/20_review_impact.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(summary, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
