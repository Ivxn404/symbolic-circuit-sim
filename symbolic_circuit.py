import sys, re, sympy as sp
import networkx as nx
import matplotlib.pyplot as plt

class Circuit:
    def __init__(self):
        self.nodes = set()
        self.elements = []
    def add(self, e): 
        self.elements.append(e)
        self.nodes.update(e.nodes())
    def from_netlist(self, netlist: str):
        lines = (l.strip() for l in netlist.split("\n") if l.strip() and not l.startswith("#"))
        for l in lines:
            m = re.match(r"([RVIC])(\w*) ([^ ]+) ([^ ]+) ([^\s]+)", l)
            if not m: continue
            typ, name, n1, n2, val = m.groups()
            if typ=='R':
                self.add(Resistor(name, n1, n2, float(val)))
            elif typ=='V':
                self.add(VoltageSource(name, n1, n2, float(val)))
            elif typ=='I':
                self.add(CurrentSource(name, n1, n2, float(val)))
            # Extend here for more types (e.g. C)

    def node_voltage_method(self):
        nodes = list(sorted(self.nodes - {'0'}))
        eqs, symbols = [], [sp.symbols(f"V_{n}") for n in nodes]
        node_map = {n: s for n,s in zip(nodes, symbols)}
        node_map['0'] = 0  # Reference
        for n in nodes:
            eq = sum(e.stamp(n, node_map) for e in self.elements)
            eqs.append(eq)
        sol = sp.solve(eqs, symbols, dict=True)
        if sol:
            sol_dct = sol[0]
            # Map to node label for display/plot
            volt_map = {str(s).split("_")[-1]: float(v) for s,v in sol_dct.items()}
            volt_map['0'] = 0.0
            return volt_map
        return {}

    def plot_circuit_graph(self, voltages=None):
        G = nx.MultiGraph()
        for el in self.elements:
            n1, n2 = el.a, el.b
            label = f"{el.name}\n{el.value}"
            G.add_edge(n1, n2, label=label)
        pos = nx.spring_layout(G, seed=42)
        plt.figure(figsize=(6,4))
        nx.draw(G, pos, with_labels=True, node_size=900, node_color='#b0e4c1', font_weight='bold')
        labels = nx.get_edge_attributes(G, 'label')
        nx.draw_networkx_edge_labels(G, pos, edge_labels=labels, font_size=10)
        if voltages:
            for n, v in voltages.items():
                x, y = pos[n]
                plt.text(x, y+0.11, f"{v:.2f}V", color='red', fontsize=12, ha='center', fontweight='bold')
        plt.title("Circuit Netlist Graph + Node Voltages")
        plt.tight_layout()
        plt.show()

class Resistor:
    def __init__(self, name, a, b, value):
        self.name, self.a, self.b, self.value = name,a,b,value
    def nodes(self): return {self.a,self.b}
    def stamp(self, node, nm):
        if node==self.a:
            return (nm[self.a]-nm[self.b])/self.value
        if node==self.b:
            return (nm[self.b]-nm[self.a])/self.value
        return 0

class VoltageSource:
    def __init__(self, name,a,b,value):
        self.name,self.a,self.b,self.value = name,a,b,value
    def nodes(self): return {self.a,self.b}
    def stamp(self, node, nm):
        # Large penalty term simulates voltage constraint between nodes (MNA for symbolic)
        K = 1e6
        if node==self.a:
            return K*(nm[self.a]-nm[self.b]-self.value)
        elif node==self.b:
            return K*(nm[self.b]-nm[self.a]+self.value)
        return 0

class CurrentSource:
    def __init__(self, name,a,b,value):
        self.name,self.a,self.b,self.value = name,a,b,value
    def nodes(self): return {self.a,self.b}
    def stamp(self, node, nm):
        if node==self.a: return -self.value
        if node==self.b: return self.value
        return 0

def main_circuit():
    print("Demo netlist:\nR1 1 0 1000\nR2 2 1 2000\nV1 2 0 10")
    net = "R1 1 0 1000\nR2 2 1 2000\nV1 2 0 10"
    circuit = Circuit()
    circuit.from_netlist(net)
    voltages = circuit.node_voltage_method()
    print("Node voltages (relative to node 0):", voltages)
    circuit.plot_circuit_graph(voltages=voltages)

if __name__ == "__main__" and "circuit" in sys.argv[0]:
    main_circuit()

