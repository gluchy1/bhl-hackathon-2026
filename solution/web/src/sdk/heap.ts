/**
 * Binary min-heap of (f, node) pairs ordered like Python tuples: by f, then by node index.
 * Struct-of-arrays storage keeps A* allocation-free per push/pop.
 */
export class MinHeap {
  private f: Float64Array;
  private node: Int32Array;
  size = 0;

  constructor(capacity = 64) {
    this.f = new Float64Array(capacity);
    this.node = new Int32Array(capacity);
  }

  private less(i: number, j: number): boolean {
    const fi = this.f[i];
    const fj = this.f[j];
    return fi < fj || (fi === fj && this.node[i] < this.node[j]);
  }

  private swap(i: number, j: number): void {
    const f = this.f[i];
    this.f[i] = this.f[j];
    this.f[j] = f;
    const n = this.node[i];
    this.node[i] = this.node[j];
    this.node[j] = n;
  }

  push(f: number, node: number): void {
    if (this.size === this.f.length) {
      const nf = new Float64Array(this.size * 2);
      nf.set(this.f);
      this.f = nf;
      const nn = new Int32Array(this.size * 2);
      nn.set(this.node);
      this.node = nn;
    }
    let i = this.size++;
    this.f[i] = f;
    this.node[i] = node;
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (!this.less(i, p)) break;
      this.swap(i, p);
      i = p;
    }
  }

  /** Removes the smallest pair and returns its node index (-1 when empty). */
  pop(): number {
    if (this.size === 0) return -1;
    const top = this.node[0];
    this.size--;
    if (this.size > 0) {
      this.f[0] = this.f[this.size];
      this.node[0] = this.node[this.size];
      let i = 0;
      for (;;) {
        const l = 2 * i + 1;
        const r = l + 1;
        let m = i;
        if (l < this.size && this.less(l, m)) m = l;
        if (r < this.size && this.less(r, m)) m = r;
        if (m === i) break;
        this.swap(i, m);
        i = m;
      }
    }
    return top;
  }
}
