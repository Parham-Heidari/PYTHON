cor_list = (
    {"I": "Iranian cor"},
    {"G": "German cor"},
    {"IT": "Italian cor"}
)
for item in cor_list:
    print(item)
    
List = []
    
entered_input = str(input("\nchoose a name of cor: "))


if entered_input == "I":
    print(
        {1:"Saipa"},
        {2:"Iran_khodro"}
    )

    A = int(input("\nchoose between this tow: "))
    if A == 1:
        print(
            {1: "pride_141 ""="" 120000"},
            {2: "pride_131 ""="" 100000"}
        )
    elif A == 2:
        print(
            {1: "peugeot_slx ""="" 500000"},
            {2: "peugeot_elx ""="" 300000"},
            {3: "peugeot_pars" " " "=" " " "450000"},
        )
    else:
        print("Please choose between 1 - 2")


        
elif entered_input == "G":
    print(
        {1:"Bmw"},
        {2:"Benz"},
        {3:""}
    )
    
    B = int(input("\nchoose between this three: "))
    if B == 1:
        print(
            {1: "bmw_5 ""="" 1000000"},
            {2: "bmw_4 ""="" 850000"},
            {3: "bmw_3 ""="" 750000"}
        )
    elif B == 2:
        print(
            {1: "benz_cls ""="" 1200000"},
            {2: "benz_G class ""="" 1500000"}
        )
    elif B == 3:
        print(
            {1: "Porsche_911 ""="" 2000000"},
            {2: "Porsche_937 ""="" 1600000"}
        )
    else:
        print("Please choose between 1 - 2 - 3")
        
    
    
elif entered_input == "IT":
    print(
        {1: "Lamborghini"},
        {2: "Ferrari"}
    )
    
    C = int(input("\nchoose between this tow"))
    if C == 1:
        print(
            {1: "lamborghini_old ""="" 1200000"},
            {2: "lamborghini_new ""="" 2000000"}
        )
    elif C == 2:
        print(
            {1: "ferrari_old ""="" 1500000"},
            {2: "ferrari_new ""="" 1800000"}
        )
    else:
        print("Please choose between 1 - 2")
        
        
else:
    print("Please enter between [I], [G], [IT]")
