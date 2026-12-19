"""Small, synthetic teaching patterns. Chemical shifts are approximate model
centres, NOT digitized experimental spectra or a literature database. OH/NH,
aromatic envelopes and higher order splittings are especially variable.
General ranges for model sanity checks:
https://www2.chemistry.msu.edu/faculty/reusch/OrgPage/nmr.htm
https://webspectra.chem.ucla.edu/irtable.html

The order of graph vertices follows the drawing; a pattern row is
    delta / atom ids (comma-separated) / optional multiplicity.
Equivalent sites share one row. Proton counts follow from standard valence.
"""
from collections import Counter

LIBRARY = []
U = 3 ** .5 / 2


def chain(elements, branches=(), orders=None):
    """Zigzag with optional (vertex number, symbol, bond order) branches."""
    coords = [(el, U*i, (i % 2)*.5) for i, el in enumerate(elements)]
    edges = [[i, i+1, (orders or {}).get(i, 1)] for i in range(1, len(coords))]
    for pos, el, order in branches:
        _, x, y = coords[pos-1]
        coords.append((el, x, y + (1 if y else -1)))
        edges.append([pos, len(coords), order])
    return coords, edges


def phenyl(tail='', oxo=False):
    # 1 = ipso, 2/6 = ortho, 3/5 = meta, 4 = para
    ring = [(0, 0), (-.5, -U), (-1.5, -U), (-2, 0), (-1.5, U), (-.5, U)]
    coords = [('C', x, y) for x, y in ring]
    edges = [[i, i % 6 + 1, 2 if i % 2 else 1] for i in range(1, 7)]
    for i, el in enumerate(tail):
        coords.append((el, 1 + 1.5*(i//2) + .5*(i % 2), U*((i+1)//2)))
        edges.append([6+i if i else 1, 7+i, 1])
    if oxo:
        coords.append(('O', 1.5, -U))
        edges.append([7, len(coords), 2])
    return coords, edges


def _signals(rows, atoms, hydrogen):
    result = []
    for row in rows.split():
        delta, indices, *mult = row.split('/')
        ids = [int(i) for i in indices.split(',')]
        attached = sum(atoms[i-1]['h'] for i in ids)
        result.append(dict(x=float(delta), ids=ids, m=mult[0] if mult else '',
                           n=attached if hydrogen else None,
                           exchange=hydrogen and atoms[ids[0]-1]['el'] in ('O', 'N')))
    return result


def add(name, smiles, drawing, h, c, ir=''):
    nodes, bonds = drawing
    atoms = []
    counts = Counter()
    for i, (el, x, y) in enumerate(nodes, 1):
        valence = sum(order for a, b, order in bonds if i in (a, b))
        n = {'C':4, 'N':3, 'O':2, 'Cl':1, 'Br':1}[el] - valence
        label = el + ('H' if n else '') + (str(n) if n > 1 else '')
        atoms.append(dict(id=i, el=el, x=round(x, 4), y=round(y, 4), label=label, h=n))
        counts[el] += 1
        counts['H'] += n
    formula = ''.join(el + (str(counts[el]) if counts[el] > 1 else '')
                      for el in ['C', 'H']+sorted(set(counts)-{'C', 'H'}) if counts[el])
    LIBRARY.append(dict(
        name=name, formula=formula, smiles=smiles, atoms=atoms, bonds=bonds,
        H=_signals(h, atoms, True), C=_signals(c, atoms, False),
        IR=[int(freq) for freq in ir.split()]))


# C4H8O2: related patterns intentionally included as competing hypotheses.
add('乙酸乙酯', 'CC(=O)OCC', chain('CCOCC', [(2,'O',2)]),
    '4.12/4/q 2.05/1/s 1.25/5/t', '170.7/2 60.4/4 20.8/1 14.2/5', '1740 1240')
add('丙酸甲酯', 'CCC(=O)OC', chain('CCCOC', [(3,'O',2)]),
    '3.67/5/s 2.32/2/q 1.14/1/t', '174.7/3 51.5/5 27.7/2 9.2/1', '1740 1190')
add('丁酸', 'CCCC(=O)O', chain('CCCCO', [(4,'O',2)]),
    '11.5/5/brs 2.35/3/t 1.65/2/m 0.95/1/t', '180.5/4 36.2/3 18.5/2 13.7/1', '1710 3000')
add('异丁酸', 'CC(C)C(=O)O', chain('CCCO', [(2,'C',1), (3,'O',2)]),
    '11.5/4/brs 2.58/2/sept 1.19/1,5/d', '183/3 34/2 19/1,5', '1710 3000')
add('甲酸异丙酯', 'O=COC(C)C', chain('OCOCC', [(4,'C',1)], {1:2}),
    '8.04/2/s 5.10/4/sept 1.30/5,6/d', '160.5/2 68.5/4 21.8/5,6', '1730 1180')
# Other acids and esters
add('乙酸', 'CC(=O)O', chain('CCO', [(2,'O',2)]),
    '11.5/3/brs 2.10/1/s', '178/2 21/1', '1710 3000')
add('丙酸', 'CCC(=O)O', chain('CCCO', [(3,'O',2)]),
    '11.5/4/brs 2.36/2/q 1.15/1/t', '181/3 27.6/2 9/1', '1710 3000')
add('乙酸甲酯', 'CC(=O)OC', chain('CCOC', [(2,'O',2)]),
    '3.67/4/s 2.07/1/s', '171/2 51.8/4 20.8/1', '1740 1240')
add('甲酸乙酯', 'O=COCC', chain('OCOCC', orders={1:2}),
    '8.06/2/s 4.21/4/q 1.28/5/t', '161/2 60.5/4 14.2/5', '1730 1180')
add('乙酸异丙酯', 'CC(=O)OC(C)C', chain('CCOCC', [(2,'O',2), (4,'C',1)]),
    '5.00/4/sept 2.04/1/s 1.23/5,7/d', '170.5/2 67.5/4 21.4/1 21.9/5,7', '1740 1240')
add('乙酸正丙酯', 'CC(=O)OCCC', chain('CCOCCC', [(2,'O',2)]),
    '4.05/4/t 2.05/1/s 1.65/5/m 0.94/6/t', '171/2 66/4 22/5 21/1 10.5/6', '1740 1240')
add('丙酸乙酯', 'CCC(=O)OCC', chain('CCCOCC', [(3,'O',2)]),
    '4.11/5/q 2.30/2/q 1.24/6/t 1.12/1/t', '174/3 60.2/5 27.8/2 14.3/6 9.2/1', '1740 1190')
# Ketones and aldehydes
add('丙酮', 'CC(=O)C', chain('CCC', [(2,'O',2)]),
    '2.17/1,3/s', '206.5/2 30.9/1,3', '1715')
add('丁酮', 'CC(=O)CC', chain('CCCC', [(2,'O',2)]),
    '2.44/3/q 2.13/1/s 1.05/4/t', '209.5/2 36.9/3 29.5/1 7.9/4', '1715')
add('3-戊酮', 'CCC(=O)CC', chain('CCCCC', [(3,'O',2)]),
    '2.39/2,4/q 1.05/1,5/t', '211/3 36/2,4 8/1,5', '1715')
add('2-戊酮', 'CC(=O)CCC', chain('CCCCC', [(2,'O',2)]),
    '2.40/3/t 2.13/1/s 1.59/4/m 0.92/5/t', '209/2 45/3 30/1 17/4 13.8/5', '1715')
add('乙醛', 'CC=O', chain('CCO', orders={2:2}),
    '9.8/2/q 2.21/1/d', '200/2 30/1', '1730 2720')
add('丙醛', 'CCC=O', chain('CCCO', orders={3:2}),
    '9.78/3/t 2.45/2/qd 1.08/1/t', '203/3 37.5/2 6.5/1', '1730 2720')
add('丁醛', 'CCCC=O', chain('CCCCO', orders={4:2}),
    '9.76/4/t 2.43/3/td 1.66/2/m 0.95/1/t', '203/4 46/3 15.6/2 13.6/1', '1730 2720')
add('异丁醛', 'CC(C)C=O', chain('CCCO', [(2,'C',1)], {3:2}),
    '9.62/3/d 2.42/2/m 1.11/1,5/d', '205/3 41/2 15.4/1,5', '1730 2720')
# Alcohols and ethers
add('甲醇', 'CO', chain('CO'), '3.48/1/s 2.2/2/brs', '50/1', '3350 1040')
add('乙醇', 'CCO', chain('CCO'), '3.65/2/q 1.20/1/t 2.2/3/brs', '58.3/2 18.4/1', '3350 1050')
add('乙二醇', 'OCCO', chain('OCCO'), '3.70/2,3/s 2.8/1,4/brs', '63.5/2,3', '3350 1050')
add('异丙醇', 'CC(O)C', chain('CCC', [(2,'O',1)]),
    '3.96/2/sept 1.18/1,3/d 2.2/4/brs', '64.5/2 25.4/1,3', '3350 1100')
add('正丙醇', 'CCCO', chain('CCCO'),
    '3.61/3/t 1.58/2/m 0.93/1/t 2.2/4/brs', '64.5/3 25.8/2 10.2/1', '3350 1050')
add('正丁醇', 'CCCCO', chain('CCCCO'),
    '3.63/4/t 1.55/3/m 1.38/2/m 0.93/1/t 2.2/5/brs', '62.8/4 35/3 19.1/2 13.8/1', '3350 1050')
add('异丁醇', 'CC(C)CO', chain('CCCO', [(2,'C',1)]),
    '3.39/3/d 1.74/2/m 0.91/1,5/d 2.2/4/brs', '69.6/3 30.7/2 19/1,5', '3350 1050')
add('乙醚', 'CCOCC', chain('CCOCC'),
    '3.42/2,4/q 1.20/1,5/t', '66/2,4 15.2/1,5', '1110')
add('甲乙醚', 'COCC', chain('COCC'),
    '3.42/3/q 3.32/1/s 1.18/4/t', '66.5/3 58.2/1 15.1/4', '1110')
add('二甲醚', 'COC', chain('COC'), '3.32/1,3/s', '58.5/1,3', '1110')
# Aromatic compounds. Equivalent sites shown jointly. Actual aromatic
# splitting can be more complex than these first-order approximations.
add('苯', 'c1ccccc1', phenyl(), '7.36/1,2,3,4,5,6/s', '128.4/1,2,3,4,5,6', '1600 3030')
add('甲苯', 'Cc1ccccc1', phenyl('C'),
    '7.17/2,6/d 7.26/3,5/t 7.15/4/t 2.34/7/s',
    '137.9/1 129.2/2,6 128.3/3,5 125.4/4 21.4/7', '1600 3030')
add('乙苯', 'CCc1ccccc1', phenyl('CC'),
    '7.19/2,6/d 7.28/3,5/t 7.17/4/t 2.64/7/q 1.23/8/t',
    '144/1 128.4/3,5 127.9/2,6 125.8/4 29/7 15.5/8', '1600 3030')
add('苯酚', 'Oc1ccccc1', phenyl('O'),
    '6.78/2,6/d 7.22/3,5/t 6.91/4/t 5.0/7/brs',
    '155.5/1 129.8/3,5 121.0/4 115.4/2,6', '3350 1600 3030 1230')
add('苯甲醚', 'COc1ccccc1', phenyl('OC'),
    '6.89/2,6/d 7.27/3,5/t 6.94/4/t 3.80/8/s',
    '159.4/1 129.5/3,5 120.7/4 113.9/2,6 55.3/8', '1600 3030 1240')
add('苯甲醇', 'OCc1ccccc1', phenyl('CO'),
    '7.35/2,6/d 7.37/3,5/t 7.28/4/t 4.64/7/s 2.2/8/brs',
    '140.9/1 128.6/3,5 127.7/4 127/2,6 65.3/7', '3350 1600 3030 1070')
add('苯甲醛', 'O=Cc1ccccc1', phenyl('C', True),
    '7.88/2,6/d 7.53/3,5/t 7.63/4/t 10.01/7/s',
    '192.3/7 136.5/1 134.5/4 129.8/2,6 128.9/3,5', '1700 2720 1600')
add('苯乙酮', 'CC(=O)c1ccccc1', phenyl('CC', True),
    '7.95/2,6/d 7.56/4/t 7.46/3,5/t 2.60/8/s',
    '198.0/7 137.2/1 133.1/4 128.7/3,5 128.3/2,6 26.6/8', '1685 1600')
add('苯甲酸', 'O=C(O)c1ccccc1', phenyl('CO', True),
    '8.11/2,6/d 7.47/3,5/t 7.61/4/t 12.0/8/brs',
    '172/7 129.5/1 133.8/4 130.2/2,6 128.5/3,5', '1690 3000 1600')
add('苯甲酸甲酯', 'COC(=O)c1ccccc1', phenyl('COC', True),
    '8.05/2,6/d 7.44/3,5/t 7.56/4/t 3.92/9/s',
    '167/7 130.3/1 132.9/4 129.7/2,6 128.4/3,5 52/9', '1720 1600 1280')
add('苯甲酸乙酯', 'CCOC(=O)c1ccccc1', phenyl('COCC', True),
    '8.05/2,6/d 7.44/3,5/t 7.56/4/t 4.36/9/q 1.38/10/t',
    '166.5/7 130.4/1 132.9/4 129.6/2,6 128.3/3,5 61/9 14.4/10', '1720 1600 1280')
# N-containing and halogenated examples
add('乙腈', 'CC#N', ([('C',0,0), ('C',1,0), ('N',2,0)], [[1,2,1],[2,3,3]]),
    '2.00/1/s', '118/2 2/1', '2250')
add('乙酰胺', 'CC(=O)N', chain('CCN', [(2,'O',2)]), '2.0/1/s 6/3/brs', '172/2 23/1', '1660 3350')
add('苯胺', 'Nc1ccccc1', phenyl('N'),
    '6.65/2,6/d 7.13/3,5/t 6.74/4/t 3.6/7/brs',
    '146.3/1 129.4/3,5 118.7/4 115.1/2,6', '3400 1600 3030')
add('溴乙烷', 'CCBr', chain(['C','C','Br']), '3.42/2/q 1.67/1/t', '27/2 19/1', '620')
add('氯乙烷', 'CCCl', chain(['C','C','Cl']), '3.54/2/q 1.48/1/t', '40/2 18/1', '730')

# Homologous series: coarse teaching estimates for simple aryl side chains.
for n,alkyl in [(2,'乙'),(3,'正丙'),(4,'正丁'),(5,'正戊')]:
    for family in ('ether','alkyl','ketone'):
        if family=='alkyl' and n==2: continue
        if family=='ketone' and n==5: continue
        if family=='ether':
            title='苯'+alkyl+'醚'
            side='O'+'C'*n
            h='6.9/2,6/d 7.27/3,5/t 6.95/4/t'
            c='159/1 129.5/3,5 120.7/4 114.4/2,6'
            ir='1600 3030 1240'
            side0=(4.01,64 if n==2 else 68)
        elif family=='alkyl':
            title=alkyl+'苯'
            side='C'*n
            h='7.18/2,6/d 7.28/3,5/t 7.16/4/t'
            c='143/1 128.4/3,5 128.4/2,6 125.8/4'
            ir='1600 3030'
            side0=(2.61,36)
        else:
            title={2:'丙酰苯',3:'正丁酰苯',4:'正戊酰苯'}[n]
            side='C'+'C'*n
            h='7.95/2,6/d 7.56/4/t 7.46/3,5/t'
            c='137/1 133/4 128.6/3,5 128/2,6 199/7'
            ir='1690 1600'
            side0=(2.96,32 if n==2 else 40)
        for k in range(n):
            i=(7 if family=='alkyl' else 8)+k
            if k==0:
                x,y=side0
                mult='q' if n==2 else 't'
            elif k==n-1:
                x,y=(1.35 if family=='ether' else 1.18,14) if n==2 else (.94,14)
                mult='t'
            elif k==1:
                x,y=1.68, (18 if family=='ketone' else 23) if n==3 else (26 if family=='ketone' else 32)
                mult='m'
            else:
                x,y=1.36,22 if k==n-2 else 29
                mult='m'
            h+=f' {x}/{i}/{mult}'
            c+=f' {y}/{i}'
        smiles='C'*n+{'alkyl':'','ether':'O','ketone':'C(=O)'}[family]+'c1ccccc1'
        add(title,smiles,phenyl(side,family=='ketone'),h,c,ir)


# Five-membered heterocycles. The exchangeable NH line is highly variable.
def five_member(hetero):
    nodes = [('C', 0, -0.85), ('C', .81, -.26), ('C', .5, .69),
             ('C', -.5, .69), (hetero, -.81, -.26), ('O', 0, -1.85)]
    return nodes, [[i, i % 5 + 1, 1] for i in range(1,6)] + [[1, 6, 2]]


add('2-吡咯烷酮', 'O=C1CCCN1', five_member('N'),
    '2.33/2/t 2.08/3/m 3.42/4/t 7.4/5/brs', '179/1 30/2 21/3 42/4', '1690 3300')
add('γ-丁内酯', 'O=C1CCCO1', five_member('O'),
    '2.5/2/t 2.23/3/m 4.35/4/t', '177/1 28/2 22/3 68/4', '1770 1180')
