#!/usr/bin/python3
"""Small, deterministic overlay for the constrained normal equations."""
from pathlib import Path
import os
os.chdir(Path(__file__).resolve().parent)
dest=Path('edition')
dest.mkdir(exist_ok=True)
src=Path('../archive/CUR01/curve/overlay')
for file in sorted(src.glob('*.hpp')):
    buff=file.read_text()
    if file.name=='linear.hpp':
        def sub(x,y):
            global buff
            assert buff.count(x)==1
            buff=buff.replace(x,y)
        sub('    A5 keep;', '''    A5 keep;
    bool anchor=false;
    Eigen::Matrix<double,5,2> correction;''')
        sub('        keep=(movement*movement)*z;', '''        anchor=p.get("anchor",false).asBool();
        if(anchor){
            Eigen::Matrix2d G=z.topLeftCorner<2,2>();
            if(G.determinant()<=0)throw std::runtime_error("two-arc restriction lost rank");
            correction=z.leftCols<2>()*G.inverse();
            if((last.transpose()*correction).norm()>1.e-8)throw std::runtime_error("anchor terminal drift");
        }
        keep=(movement*movement)*z;''')
        sub('        return u;\n    }\n};','''        if(anchor){
            Eigen::Matrix2d residual=previous.topRows<2>()-u.topRows<2>();
            u.noalias()+=correction*residual;
            u.topRows<2>()=previous.topRows<2>();
        }
        return u;
    }
};''')
    (dest/file.name).write_text(buff)

