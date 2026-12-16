"""Postes de contrôle : carrefours et marchés connus de Kinshasa (nom, district, latitude, longitude)."""
POSTES = [
    ('Gare centrale', 'Lukunga', -4.3035, 15.3125), ('Marché central', 'Lukunga', -4.3200, 15.3105),
    ('Place Victoire', 'Funa', -4.3370, 15.3125), ('Stade des Martyrs', 'Lukunga', -4.3340, 15.2965),
    ('Rond-point Ngaba', 'Mont-Amba', -4.3735, 15.3075), ('Université de Kinshasa', 'Mont-Amba', -4.4250, 15.3085),
    ('Kintambo Magasin', 'Lukunga', -4.3185, 15.2755), ('Bandalungwa', 'Funa', -4.3395, 15.2835),
    ('Marché Gambela', 'Lukunga', -4.3290, 15.3020), ('Limete, boulevard Lumumba', 'Mont-Amba', -4.3495, 15.3400),
    ('Matete', 'Mont-Amba', -4.3765, 15.3300), ('Masina, marché de la Liberté', 'Tshangu', -4.3870, 15.3880),
    ('Aéroport de N’djili', 'Tshangu', -4.3860, 15.4440), ('Kimbanseke', 'Tshangu', -4.4300, 15.3990),
    ('Ngiri-Ngiri', 'Funa', -4.3510, 15.2980), ('Kasa-Vubu', 'Funa', -4.3410, 15.3050),
]


def poste_proche(lat, lon):
    return min(POSTES, key=lambda p: (p[2] - lat) ** 2 + (p[3] - lon) ** 2)
