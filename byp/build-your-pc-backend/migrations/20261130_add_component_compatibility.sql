-- Compatibilidade técnica estruturada para componentes.
ALTER TABLE componentes ADD COLUMN IF NOT EXISTS soquete VARCHAR(80);
ALTER TABLE componentes ADD COLUMN IF NOT EXISTS tipo_memoria VARCHAR(40);
ALTER TABLE componentes ADD COLUMN IF NOT EXISTS formato VARCHAR(40);
ALTER TABLE componentes ADD COLUMN IF NOT EXISTS formatos_suportados JSON;
ALTER TABLE componentes ADD COLUMN IF NOT EXISTS comprimento_mm INTEGER;
ALTER TABLE componentes ADD COLUMN IF NOT EXISTS comprimento_gpu_max_mm INTEGER;
ALTER TABLE componentes ADD COLUMN IF NOT EXISTS consumo_w INTEGER;
ALTER TABLE componentes ADD COLUMN IF NOT EXISTS potencia_w INTEGER;

UPDATE componentes
SET nome = 'NVIDIA GeForce RTX 4090 Founders Edition',
    specs = '24GB GDDR6X, 450W TDP, 304mm',
    serie = 'RTX 4090 FE',
    comprimento_mm = COALESCE(comprimento_mm, 304)
WHERE categoria_id = 'placa-video' AND nome = 'NVIDIA RTX 4090';
UPDATE componentes
SET nome = 'AMD Radeon RX 7900 XTX Reference',
    specs = '24GB GDDR6, 355W TDP, 287mm',
    serie = 'RX 7900 XTX',
    comprimento_mm = COALESCE(comprimento_mm, 287)
WHERE categoria_id = 'placa-video' AND nome = 'AMD RX 7900 XTX';
UPDATE componentes
SET nome = 'ASUS Dual GeForce RTX 3060 V2 OC 12GB',
    marca = 'ASUS',
    specs = '12GB GDDR6, 170W TDP, 200mm',
    serie = 'Dual RTX 3060 V2 OC',
    comprimento_mm = COALESCE(comprimento_mm, 200)
WHERE categoria_id = 'placa-video' AND nome = 'RTX 3060 12GB';

UPDATE componentes
SET soquete = COALESCE(soquete, 'LGA1700'),
    consumo_w = COALESCE(consumo_w, 253)
WHERE nome IN ('Intel Core i9-13900K', 'Intel Core i7-13700K');
UPDATE componentes
SET soquete = COALESCE(soquete, 'AM5'),
    consumo_w = COALESCE(consumo_w, 230)
WHERE nome = 'AMD Ryzen 9 7950X';
UPDATE componentes
SET soquete = COALESCE(soquete, 'AM5'),
    consumo_w = COALESCE(consumo_w, 142)
WHERE nome = 'AMD Ryzen 5 7600X';
UPDATE componentes SET consumo_w = COALESCE(consumo_w, 450)
WHERE nome = 'NVIDIA GeForce RTX 4090 Founders Edition';
UPDATE componentes SET consumo_w = COALESCE(consumo_w, 355)
WHERE nome = 'AMD Radeon RX 7900 XTX Reference';
UPDATE componentes SET consumo_w = COALESCE(consumo_w, 170)
WHERE nome = 'ASUS Dual GeForce RTX 3060 V2 OC 12GB';
UPDATE componentes SET tipo_memoria = COALESCE(tipo_memoria, 'DDR5')
WHERE nome = 'Corsair Vengeance 32GB';
UPDATE componentes SET tipo_memoria = COALESCE(tipo_memoria, 'DDR4')
WHERE nome = 'Kingston Fury 16GB';
UPDATE componentes
SET soquete = COALESCE(soquete, 'AM5'),
    tipo_memoria = COALESCE(tipo_memoria, 'DDR5'),
    formato = COALESCE(formato, 'ATX')
WHERE nome = 'ASUS ROG Crosshair X670';
UPDATE componentes
SET soquete = COALESCE(soquete, 'LGA1700'),
    tipo_memoria = COALESCE(tipo_memoria, 'DDR4'),
    formato = COALESCE(formato, 'MICRO-ATX')
WHERE nome = 'MSI MAG B660M DDR4';
UPDATE componentes SET potencia_w = COALESCE(potencia_w, 850)
WHERE nome = 'Corsair RM850x';
UPDATE componentes
SET formatos_suportados = COALESCE(
        formatos_suportados,
        '["ATX", "MICRO-ATX", "MINI-ITX"]'::json
    ),
    comprimento_gpu_max_mm = COALESCE(comprimento_gpu_max_mm, 381)
WHERE nome = 'NZXT H510';
