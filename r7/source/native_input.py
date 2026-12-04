from grid_input import load_view
from table_text import norm

def native_view(folder,image,index):
    matrix,grid,seconds,size=load_view(folder,image,index)
    # Table header, object name, group tag and link are textual keys. Historical
    # value parsing treats numeric/absence strings separately and is left intact.
    out=[[norm(t) if r==0 or c<3 else t for c,t in enumerate(row)] for r,row in enumerate(matrix)]
    return out,grid,seconds,size
