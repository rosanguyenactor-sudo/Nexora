// Dữ liệu on-chain đã kiểm chứng (Solana mainnet RPC qua Make, 12/12/2026)
// Ví: 42ZrQBQPzzFLsJrsggirhF5wdPv8iDxVHUY8yTknWdz7
// Token: Heartbeat ($BEAT) 3yEaiiDXzAsvSkEpoksMH6UPMhoMym1bwDTfqyd4pump
// Pool PumpSwap: 12y22NrWKkEM7evms59xr8VFcBoLu1aqspmtv77DQXv2 (tạo lúc 1797052517 = 05:15:17 UTC)
window.DATA = {
  wallet: "42ZrQBQPzzFLsJrsggirhF5wdPv8iDxVHUY8yTknWdz7",
  mint: "3yEaiiDXzAsvSkEpoksMH6UPMhoMym1bwDTfqyd4pump",
  pool: "12y22NrWKkEM7evms59xr8VFcBoLu1aqspmtv77DQXv2",
  poolCreated: 1797052517,
  supply: 941068537.397497,      // getAccountInfo: mintAuthority null, freezeAuthority null, updateAuthority null
  solUsd: 0.0008405 / 0.00001452, // DexScreener priceUsd / priceNative lúc lấy dữ liệu (~57,89)
  // solBefore/solAfter = số dư SOL của ví trước/sau giao dịch (pre/postBalances)
  // beatAfter = số dư BEAT của ví sau giao dịch (postTokenBalances)
  trades: [
    { side: "buy",  time: 1797052567, sig: "5qE4qcEF1AUBZTeoiwiPDn8wsXauNpKSizk3mpcMqAicp6QVK8njgzhiTkaVtfQYphE18cejQXVPyXdkaN795umd", solBefore: 11.895022147, solAfter: 7.874249797,  beatAfter: 8736793.874533, poolSol: 74.763810958, poolBeat: 194598115.751963 },
    { side: "sell", time: 1797052724, sig: "FeTT3bSMHey9PyvKg8NXE8njGyKKxFcY79WzTXx2c1rZXTGpMqbWrXBkXX9TjApvfsXqng7snGNmHyg2rBVgp3R", solBefore: 7.874249797,  solAfter: 12.749801682, beatAfter: 4485642.668263 },
    { side: "sell", time: 1797057797, sig: "43KbNFs7SAc27djdm73WW1f6sDUNjGVHUhuySSJFSi9jGjzmxq7v3nRJ8WBj5oraVAJaypptj4ba8nXMkZiXdMjH", solBefore: 12.749801682, solAfter: 22.707422451, beatAfter: 3680694.608227, poolSolBefore: 557.578880375 },
    { side: "sell", time: 1797057808, sig: "5J6jGwEhKGRAzw2PKRGBCMKaEFrAg2fAEAbYE7VnDFMzX5n9cTeY3a1D7AV7xEY9Mv5nk9X9H8PDbKCiPBfsin9M", solBefore: 22.707422451, solAfter: 32.423130122, beatAfter: 2871948.020462 },
    { side: "sell", time: 1797057816, sig: "4Thi3bDnMoLEvAYRPAQoQtSauNRxTnk7m516WGVU1ZUx1F1VTfrpsezJrxEDQFSzXQA1UjzXPQrKjRNtaEzeP3WG", solBefore: 32.423130122, solAfter: 42.266830134, beatAfter: 2047196.490132 },
    { side: "sell", time: 1797057822, sig: "3d4beS8GyDprRMawhcdJdKiqD5D6qyi7QJikMrB6Zzf4k2wm3nE568qvxXu4yecpP4ozR5P6tKTFnsif9hqE9Ate", solBefore: 42.266830134, solAfter: 52.03965351,  beatAfter: 1209602.449525 },
    { side: "sell", time: 1797057833, sig: "BpTjtjZfkEJjefKxxkPwecdJ119ujpcCzgva7MMJsS6WchkBZMTG3TtmQSWHuqFe3av2pRaVE3Ehhd7fuyaymcT", solBefore: 52.03965351,  solAfter: 61.761306594, beatAfter: 333876.788454 },
    { side: "sell", time: 1797057835, sig: "4uv8ZhxH5AGrEsQ289QN34s7BNLfdUBRb5TRqEzrTNHjLMi8vRnPDn75mjzQbMHJfvniSrbB7yUFtMMdJ1Mw79W7", solBefore: 61.761306594, solAfter: 65.548729504, beatAfter: 0.000049 }
  ],
  // GeckoTerminal OHLCV nến 5 phút (USD), [openTime, open, high, low, close]
  candles: [
    [1797052500, 2.5177e-5, 8.8223e-5, 1.7735e-5, 7.9921e-5],
    [1797052800, 7.9921e-5, 1.07686e-4, 5.9656e-5, 9.9842e-5],
    [1797053100, 9.9842e-5, 1.88655e-4, 7.5163e-5, 1.67084e-4],
    [1797053400, 1.67084e-4, 2.77509e-4, 1.58797e-4, 2.32464e-4],
    [1797053700, 2.32464e-4, 2.80939e-4, 1.79286e-4, 2.41177e-4],
    [1797054000, 2.41177e-4, 3.40030e-4, 2.14324e-4, 3.23278e-4],
    [1797054300, 3.23278e-4, 3.78128e-4, 2.74530e-4, 3.43628e-4],
    [1797054600, 3.43628e-4, 6.22344e-4, 3.36223e-4, 4.41526e-4],
    [1797054900, 4.41526e-4, 4.41786e-4, 2.83831e-4, 4.02332e-4],
    [1797055200, 4.02332e-4, 4.55601e-4, 3.01058e-4, 3.54701e-4],
    [1797055500, 3.54701e-4, 5.93779e-4, 3.09982e-4, 4.99486e-4],
    [1797055800, 4.99486e-4, 9.67406e-4, 4.97663e-4, 9.19068e-4],
    [1797056100, 9.19068e-4, 1.086155e-3, 7.13347e-4, 8.18941e-4],
    [1797056400, 8.18941e-4, 1.083092e-3, 7.62519e-4, 9.20348e-4],
    [1797056700, 9.20348e-4, 9.97928e-4, 8.11302e-4, 8.48207e-4],
    [1797057000, 8.48207e-4, 9.00413e-4, 7.20112e-4, 8.71378e-4],
    [1797057300, 8.71378e-4, 9.31116e-4, 7.24903e-4, 8.22867e-4],
    [1797057600, 8.22867e-4, 8.72255e-4, 6.45914e-4, 7.02078e-4]
  ]
};
