// Propriedades do plic_arbiter, verificadas na netlist Verilog que o GHDL sintetiza do VHDL.
// O árbitro é combinacional: para toda entrada, o_id é a fonte pendente e habilitada de maior prioridade
// diferente de zero, com desempate pelo menor identificador, e zero sem candidata, qualquer que seja o limiar;
// o_irq vale exatamente quando alguma fonte pendente e habilitada está estritamente acima do limiar.
`ifndef SOURCES
`define SOURCES 6
`endif
`ifndef PBITS
`define PBITS 3
`endif
`ifndef IDW
`define IDW 3
`endif
module props (input clk);
  localparam N = `SOURCES, P = `PBITS, W = `IDW;
  (* anyseq *) wire [N:1] pend, en;
  (* anyseq *) wire [N*P-1:0] pri;
  (* anyseq *) wire [P-1:0] thr;
  wire [W-1:0] id;
  wire irq;

  plic_arbiter dut (.i_pending(pend), .i_enable(en), .i_priorities(pri), .i_threshold(thr), .o_id(id), .o_irq(irq));

  // Candidata ao claim: pendente, habilitada e com prioridade diferente de zero. Acima: a que também passa do limiar.
  reg [N:1] cand, above;
  always @(*) begin : cand_block
    integer c;
    for (c = 1; c <= N; c = c + 1) begin
      cand[c] = pend[c] && en[c] && (pri[(c-1)*P +: P] != 0);
      above[c] = pend[c] && en[c] && (pri[(c-1)*P +: P] > thr);
    end
  end

  wire [P-1:0] win_pri = pri[(id == 0 ? 0 : id - 1) * P +: P];

  always @(*) begin
    // 1. O identificador é zero exatamente quando não existe candidata, e a vencedora é uma candidata.
    assert ((id == 0) == (cand == 0));
    if (id != 0) assert (id <= N && cand[id]);
    // 2. Há pedido de interrupção exatamente quando alguma fonte passa do limiar, e a vencedora passa também.
    assert (irq == (above != 0));
    if (irq) assert (win_pri > thr);
  end
  // 3. Nenhuma candidata tem prioridade maior que a da vencedora, e na igualdade o identificador é maior.
  genvar g;
  generate for (g = 1; g <= N; g = g + 1) begin : per_candidate
    always @(*) if (cand[g])
      assert (pri[(g-1)*P +: P] < win_pri || (pri[(g-1)*P +: P] == win_pri && g >= id));
  end endgenerate

`ifdef COVER
  always @(*) begin
    cover (irq && id == 1);
    cover (irq && id == N);
    cover (id == 0 && pend != 0);
    cover (!irq && id != 0 && thr == {P{1'b1}});
    cover (cand[1] && cand[2] && pri[0 +: P] == pri[P +: P] && id == 1);
  end
`endif
endmodule
