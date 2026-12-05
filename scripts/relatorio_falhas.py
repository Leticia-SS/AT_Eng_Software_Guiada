import sys
from sqlalchemy import create_engine, text

def main():
    engine = create_engine('sqlite:///entregas.db')
    conn = engine.connect()
    
    # Query for failed deliveries (status 'CANCELADA' ou 'EXTRAVIADA')
    query = text("SELECT endereco_origem FROM entregas WHERE status IN ('CANCELADA', 'EXTRAVIADA')")
    result = conn.execute(query)
    
    regions = {}
    for row in result:
        endereco = row[0]
        # Extract last word as region
        if endereco:
            region = endereco.split()[-1]
            regions[region] = regions.get(region, 0) + 1
    
    # Sort by count descending
    sorted_regions = sorted(regions.items(), key=lambda x: x[1], reverse=True)
    
    # Print as simple table
    print("Região | Falhas")
    print("-------|-------")
    for region, count in sorted_regions:
        print(f"{region} | {count}")

if __name__ == '__main__':
    main()
