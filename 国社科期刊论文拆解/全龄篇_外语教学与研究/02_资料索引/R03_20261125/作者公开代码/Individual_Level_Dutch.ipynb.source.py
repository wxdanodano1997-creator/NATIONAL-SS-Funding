
# CELL 1
import numpy as np
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
import csv
import warnings
from scipy.stats import sem
import random
import itertools
from scipy import stats
from statsmodels.formula.api import ols
from statsmodels.stats.anova import anova_lm
from statsmodels.stats.multicomp import pairwise_tukeyhsd
import statsmodels.api as sm
from itertools import combinations
import pingouin as pg
from statsmodels.stats.weightstats import ttest_ind
from math import sqrt
pd.set_option('mode.chained_assignment', None) # settingwithcopywarning ignore
random.seed(1) # set seed

# CELL 2
# Load free association data
data_df = pd.read_csv('associationData.csv', sep= ";")
data_df

# CELL 3
# Load user data
user_df = pd.read_csv('users.csv', sep= ";")
user_df

# CELL 4
# Merge two dataframes
user_df = user_df[['recodedPP_ID','age','sexe']]
merged_df = pd.merge(left=data_df, right=user_df, left_on='recodedPP_ID', right_on='recodedPP_ID')
merged_df

# CELL 6
age_df = [None,None,None,None,None,None,None]

age_df[0] = merged_df[(merged_df['age'] >=16) & (merged_df['age']<20)]
age_df[1] = merged_df[(merged_df['age'] >=20) & (merged_df['age']<30)]
age_df[2] = merged_df[(merged_df['age'] >=30) & (merged_df['age']<40)]
age_df[3] = merged_df[(merged_df['age'] >=40) & (merged_df['age']<50)]
age_df[4] = merged_df[(merged_df['age'] >=50) & (merged_df['age']<60)]
age_df[5] = merged_df[(merged_df['age'] >=60) & (merged_df['age']<70)]
age_df[6] = merged_df[(merged_df['age'] >=70) & (merged_df['age']<80)]

for i in range(7):
       
    ## Remove the data from participants who did not respond to all instructions
    id_list = list(age_df[i].recodedPP_ID.drop_duplicates())
    for pp_id in id_list:
        tmp = age_df[i][age_df[i].recodedPP_ID == pp_id]
        asso = list(list(tmp.asso1) + list(tmp.asso2) + list(tmp.asso3))
        asso = [x for x in asso if x != 'x']
        if len(asso) == 0:
            ind = age_df[i][age_df[i].recodedPP_ID == pp_id].index
            age_df[i].drop(ind, inplace = True)
    
    # Randomly sample 1000 participant per age group
    age_df[i] = age_df[i][age_df[i]['recodedPP_ID'].isin(random.sample(list(age_df[i].recodedPP_ID.drop_duplicates()),1000))]
    
df = pd.concat([age_df[0], age_df[1], age_df[2], age_df[3], age_df[4], age_df[5], age_df[6]])

# CELL 7
# count average number of cues per age group
cue_avg =  list()
for i in range(7):
    participant = list(age_df[i].recodedPP_ID.drop_duplicates())
    tmp_list = list()
    for p in participant:
        tmp = age_df[i][age_df[i]['recodedPP_ID'] == p]
        tmp_list.append(len(list(tmp.cue)))
    cue_avg.append(np.mean(tmp_list))
print(cue_avg)

# CELL 8


# CELL 10
# Build The Conglomerate Network

G = nx.Graph()
G.add_nodes_from(list(set(list(df.cue) + list(df.asso1) + list(df.asso2) + list(df.asso3))))

for i in range(len(df)):
    # nodes = cue and associates
    node1 = df.iloc[i].cue
    node2 = df.iloc[i].asso1
    node3 = df.iloc[i].asso2
    node4 = df.iloc[i].asso3
    
    # node1 - node2
    if node2 != 'x':
        if (node1, node2) in G.edges():
            G.edges()[(node1, node2)]['weight'] = G.edges()[(node1, node2)]['weight'] +1
        else:
            G.add_edge(node1, node2, weight=1)
    
    # node1 - node3
    if node3 != 'x':
        if (node1, node3) in G.edges():
            G.edges()[(node1, node3)]['weight'] = G.edges()[(node1, node3)]['weight'] +1
        else:
            G.add_edge(node1, node3, weight=1)

    # node1 - node4
    if node4 != 'x':
        if (node1, node4) in G.edges():
            G.edges()[(node1, node4)]['weight'] = G.edges()[(node1, node4)]['weight'] +1
        else:
            G.add_edge(node1, node4, weight=1)
    
    # node2 - node3
    if (node2 != 'x') & (node3 != 'x'):
        if (node2, node3) in G.edges():
            G.edges()[(node2, node3)]['weight'] = G.edges()[(node2, node3)]['weight'] +1
        else:
            G.add_edge(node2, node3, weight=1)
        
    # node2 - node4
    if (node2 != 'x') & (node4 != 'x'):
        if (node2, node4) in G.edges():
            G.edges()[(node2, node4)]['weight'] = G.edges()[(node2, node4)]['weight'] +1
        else:
            G.add_edge(node2, node4, weight=1)
        
    # node3 - node4
    if (node3 != 'x') & (node4 != 'x'):
        if (node3, node4) in G.edges():
            G.edges()[(node3, node4)]['weight'] = G.edges()[(node3, node4)]['weight'] +1
        else:
            G.add_edge(node3, node4, weight=1)

# CELL 11
# Check the conglomerate network is one component or not
nx.is_connected(G)

# CELL 12
# The number of nodes and edges
print(G.number_of_nodes())
print(G.number_of_edges())

# CELL 13
# Use the largest component
Gcc = sorted(nx.connected_components(G), key=len, reverse=True)
G = G.subgraph(Gcc[0])

# CELL 14
# The number of nodes and edges
print(G.number_of_nodes())
print(G.number_of_edges())

# CELL 15
# Set edge distance(1/weight)
g_distance_dict = {(e1, e2): 1 / weight for e1, e2, weight in G.edges(data='weight')}
nx.set_edge_attributes(G, g_distance_dict, 'distance')

# CELL 16


# CELL 18
# Degree
degree_df = pd.DataFrame(dict(G.degree()).items(), columns=['node', 'degree'])

# CELL 19
# Weighted Degree
degree_weight_df = pd.DataFrame(dict(G.degree(weight='weight')).items(), columns=['node', 'degree_weight'])

# CELL 20
# Clustering Coefficient
clustering_df = pd.DataFrame(dict(nx.clustering(G)).items(), columns=['node', 'clustering'])

# CELL 21
# Betweenness Centrality
# Caution: this operation takes a very long time
betweenness_df = pd.DataFrame(dict(nx.betweenness_centrality(G, weight='distance')).items(), columns=['node', 'betweenness'])

# CELL 23
# Merge statistics data frames
tmp = pd.concat([degree_df.set_index('node'),degree_weight_df.set_index('node')], axis=1, join='inner').reset_index()
tmp = pd.concat([tmp.set_index('node'),clustering_df.set_index('node')], axis=1, join='inner').reset_index()
result_df = pd.concat([tmp.set_index('node'),betweenness_df.set_index('node')], axis=1, join='inner').reset_index()

# CELL 24
# Save the associates answered by each participant as a dict type
ind_asso = list()

for i in range(7):
    id_list = list(age_df[i].recodedPP_ID.drop_duplicates())
    ind_dict = dict()
    
    for pp_id in id_list:
        tmp = age_df[i][age_df[i]['recodedPP_ID'] == pp_id]
        asso = list(list(tmp.asso1) + list(tmp.asso2) + list(tmp.asso3))
        asso = [x for x in asso if x != 'x']
        ind_dict[pp_id] = asso
        
    ind_asso.append(ind_dict)

# CELL 25
# Organize the statistics of the associates answered by each participant into a data frame
final_df = list()

for i in range(7):
    tmp_df = pd.DataFrame()
    id_list = sorted(ind_asso[i].keys())
    for pp_id in id_list:
        pp_id_asso = ind_asso[i][pp_id]
        for asso in pp_id_asso:
            tmp_row = result_df[result_df['node'] == asso]
            tmp_row['id'] = pp_id
            tmp_df = pd.concat([tmp_df, tmp_row])
            
    tmp_df = tmp_df.reset_index()
    tmp_df = tmp_df.drop(['index'], axis=1)
    final_df.append(tmp_df)

# CELL 26
# Each element in final_df is the final data frame for each age group
final_df[0]

# CELL 27
final_include_node = list()
for i in range(7):
    final_include_node.append(final_df[i].copy()) # save the original final dataframe including node data

#Calculate the average for each participant and merge data frames from all age groups
for i in range(7):
    final_df[i].drop('node', axis=1, inplace=True)

age_group = [16, 20, 30, 40, 50, 60, 70]

combine_df = pd.DataFrame()

for i in range(7):
    tmp = final_df[i].groupby(['id']).mean()
    tmp['agegroup'] = age_group[i]
    combine_df = pd.concat([combine_df, tmp])
    
combine_df.reset_index(inplace=True)
combine_df= combine_df.rename(columns = {'index':'id'})

# CELL 28
combine_df

# CELL 29


# CELL 31
pairwise_distance = list()

for i in range(7):
    p_id = list(age_df[i].recodedPP_ID.drop_duplicates())
    path_len = dict()
    for p in p_id:
        path_val = list()
        tmp = age_df[i][age_df[i]['recodedPP_ID'] == p]
        for k in range(len(tmp)):
            asso = [tmp.iloc[k].asso1, tmp.iloc[k].asso2, tmp.iloc[k].asso3]
            asso = [x for x in asso if x != 'x']
            if len(asso) >= 2:
                comb = list(combinations(asso, 2))
            tmp_len_list = list()
            for c in comb:
                tmp_len_list.append(nx.shortest_path_length(G, source=c[0], target=c[1], weight='distance'))
            path_val.append(np.mean(tmp_len_list))
        path_len[p] = path_val
    pairwise_distance.append(path_len)

# CELL 32
avg_distance = list()
for i in range(7):
    tmp_dict = dict()
    for k in pairwise_distance[i].keys():
        tmp_dict[k] = np.mean(pairwise_distance[i][k])
    avg_distance.append(tmp_dict)

apd_df = pd.DataFrame()
for i in range(7):
    tmp = pd.DataFrame.from_dict(data=avg_distance[i], orient='index')
    tmp.rename(columns = {0 : 'apd'}, inplace = True)
    tmp['agegroup'] = age_group[i]
    apd_df = pd.concat([apd_df,tmp])

# CELL 33
apd_df

# CELL 34


# CELL 36
def regression(x,y):
    X, Y = x, y
    # Add a constant (intercept) to the model
    X_with_const = sm.add_constant(X)

    # Fit the regression model
    model = sm.OLS(Y, X_with_const).fit()

    # Predict the values
    pred = model.get_prediction(X_with_const)
    pred_mean = pred.predicted_mean
    pred_ci = pred.conf_int()

    return X, model, pred_mean, pred_ci

# CELL 38
X_d, model_d, pred_mean_d, pred_ci_d = regression(combine_df.agegroup, combine_df.degree)
print(model_d.summary())

# CELL 40
X_c, model_c, pred_mean_c, pred_ci_c = regression(combine_df.agegroup, combine_df.clustering)
print(model_c.summary())

# CELL 41
model_c.conf_int(alpha=0.05, cols=None)

# CELL 43
X_b, model_b, pred_mean_b, pred_ci_b = regression(combine_df.agegroup, combine_df.betweenness)
print(model_b.summary())

# CELL 45
X_a, model_a, pred_mean_a, pred_ci_a = regression(apd_df.agegroup, apd_df.apd)
print(model_a.summary())

# CELL 46
model_a.conf_int(alpha=0.05, cols=None)

# CELL 47


# CELL 50
model = ols('degree ~ C(agegroup)', combine_df).fit()
print(anova_lm(model))

# CELL 51
# Effect size
aov_degree = pg.anova(data=combine_df, dv='degree', between='agegroup', detailed=True)
degree_etaSq = aov_degree.SS[0] / (aov_degree.SS[0] + aov_degree.SS[1])
degree_etaSq

# CELL 52
# Post-hoc (Tukey’s HSD Test)
hsd = pairwise_tukeyhsd(combine_df['degree'], combine_df['agegroup'], alpha=0.05)
hsd.summary()

# CELL 54
# ANOVA
model = ols('clustering ~ C(agegroup)', combine_df).fit()
print(anova_lm(model))

# CELL 55
# Effect size
aov_clustering = pg.anova(data=combine_df, dv='clustering', between='agegroup', detailed=True)
clustering_etaSq = aov_clustering.SS[0] / (aov_clustering.SS[0] + aov_clustering.SS[1])
clustering_etaSq

# CELL 56
# Post-hoc (Tukey’s HSD Test)
hsd = pairwise_tukeyhsd(combine_df['clustering'], combine_df['agegroup'], alpha=0.05)
hsd.summary()

# CELL 58
# ANOVA
model = ols('betweenness ~ C(agegroup)', combine_df).fit()
print(anova_lm(model))

# CELL 59
# Effect size
aov_betweenness = pg.anova(data=combine_df, dv='betweenness', between='agegroup', detailed=True)
betweenness_etaSq = aov_betweenness.SS[0] / (aov_betweenness.SS[0] + aov_betweenness.SS[1])
betweenness_etaSq

# CELL 60
# Post-hoc (Tukey’s HSD Test)
hsd = pairwise_tukeyhsd(combine_df['betweenness'], combine_df['agegroup'], alpha=0.05)
hsd.summary()

# CELL 62
# ANOVA
model = ols('apd ~ C(agegroup)', apd_df).fit()
print(anova_lm(model))

# CELL 63
# Effect size
aov_pairwise = pg.anova(data=apd_df, dv='apd', between='agegroup', detailed=True)
pairwise_etaSq = aov_pairwise.SS[0] / (aov_pairwise.SS[0] + aov_pairwise.SS[1])
pairwise_etaSq

# CELL 64
# Post-hoc (Tukey’s HSD Test)
hsd = pairwise_tukeyhsd(apd_df['apd'], apd_df['agegroup'], alpha=0.05)
hsd.summary()

# CELL 66
final_fe = list()
for i in range(7):
    final_fe.append(pd.DataFrame())

final_ma = list()
for i in range(7):
    final_ma.append(pd.DataFrame())

for i in range(7):
    tmp_id = list(final_df[i].id.drop_duplicates())
    for j in tmp_id:
        if list(age_df[i][age_df[i]['recodedPP_ID'] == j].sexe)[0] == 'F':
            final_fe[i] = pd.concat([final_fe[i], final_df[i][final_df[i]['id'] == j]])
        elif list(age_df[i][age_df[i]['recodedPP_ID'] == j].sexe)[0] == 'M':
            final_ma[i] = pd.concat([final_ma[i], final_df[i][final_df[i]['id'] == j]])

# CELL 67
final_ma[0]

# CELL 68
final_fe[0]

# CELL 69
combine_ma = pd.DataFrame()
combine_fe = pd.DataFrame()

for i in range(7):
    tmp = final_ma[i].groupby(['id']).mean()
    tmp['agegroup'] = age_group[i]
    combine_ma = pd.concat([combine_ma, tmp])
    
for i in range(7):
    tmp = final_fe[i].groupby(['id']).mean()
    tmp['agegroup'] = age_group[i]
    combine_fe = pd.concat([combine_fe, tmp])

# CELL 70
apd_df.reset_index(inplace=True)
apd_df= apd_df.rename(columns = {'index':'id'})
apd_df

# CELL 71
apd_fe = list()
for i in range(7):
    apd_fe.append(pd.DataFrame())
    
apd_ma = list()
for i in range(7):
    apd_ma.append(pd.DataFrame())

for i in range(7):
    apd_i = apd_df[apd_df['agegroup'] == age_group[i]]
    tmp_id = list(apd_i.id.drop_duplicates())
    for j in tmp_id:
        if list(age_df[i][age_df[i]['recodedPP_ID'] == j].sexe)[0] == 'F':
            apd_fe[i] = pd.concat([apd_fe[i], apd_i[apd_i['id'] == j]])
        elif list(age_df[i][age_df[i]['recodedPP_ID'] == j].sexe)[0] == 'M':
            apd_ma[i] = pd.concat([apd_ma[i], apd_i[apd_i['id'] == j]])
            
apd_ma = pd.concat(apd_ma)
apd_fe = pd.concat(apd_fe)

# CELL 72


# CELL 73
def t_result(g1, g2):
    tval, pval, df = ttest_ind(g1, g2)
    cohens_d = (np.mean(g1) - np.mean(g2)) / (sqrt((np.std(g1) ** 2 + np.std(g2) ** 2) / 2))
    result = [round(np.mean(g1), 3), round(np.std(g1),3), 
              round(np.mean(g2), 3), round(np.std(g2),3),
              round(tval,2), int(df), round(pval,3), round(cohens_d,3)]
    return result

# CELL 74
degree_ttest = pd.DataFrame()
for i in range(7):
    result = t_result(combine_ma[combine_ma['agegroup'] == age_group[i]].degree, 
                      combine_fe[combine_fe['agegroup'] == age_group[i]].degree)
    degree_ttest = pd.concat([degree_ttest,pd.DataFrame(result).T])

degree_ttest.rename(columns = {0:'g1 mean', 1:'g1 std', 2:'g2 mean', 3:'g2 std', 4:'t', 5:'df', 6:'p', 7:'cohens_d'}, inplace = True)
degree_ttest

# CELL 75
clustering_ttest = pd.DataFrame()
for i in range(7):
    result = t_result(combine_ma[combine_ma['agegroup'] == age_group[i]].clustering, 
                      combine_fe[combine_fe['agegroup'] == age_group[i]].clustering)
    clustering_ttest = pd.concat([clustering_ttest,pd.DataFrame(result).T])
    
clustering_ttest.rename(columns = {0:'g1 mean', 1:'g1 std', 2:'g2 mean', 3:'g2 std', 4:'t', 5:'df', 6:'p', 7:'cohens_d'}, inplace = True)
clustering_ttest

# CELL 76
betweenness_ttest = pd.DataFrame()
for i in range(7):
    result = t_result(combine_ma[combine_ma['agegroup'] == age_group[i]].betweenness, 
                      combine_fe[combine_fe['agegroup'] == age_group[i]].betweenness)
    betweenness_ttest = pd.concat([betweenness_ttest,pd.DataFrame(result).T])
    
betweenness_ttest.rename(columns = {0:'g1 mean', 1:'g1 std', 2:'g2 mean', 3:'g2 std', 4:'t', 5:'df', 6:'p', 7:'cohens_d'}, inplace = True)
betweenness_ttest

# CELL 77
apd_ttest = pd.DataFrame()
for i in range(7):
    result = t_result(apd_ma[apd_ma['agegroup'] == age_group[i]].apd, 
                      apd_fe[apd_fe['agegroup'] == age_group[i]].apd)
    apd_ttest = pd.concat([apd_ttest,pd.DataFrame(result).T])
    
apd_ttest.rename(columns = {0:'g1 mean', 1:'g1 std', 2:'g2 mean', 3:'g2 std', 4:'t', 5:'df', 6:'p', 7:'cohens_d'}, inplace = True)
apd_ttest

# CELL 78


# CELL 80
plt.rcParams["figure.figsize"] = (15,12)

font = {'weight' : 'normal',
        'size'   : 15}
plt.rc('font', **font)


mean_degree_list_du = list()
for age in age_group:
    tmp_df = combine_df[combine_df['agegroup'] == age]
    mean_degree_list_du.append(np.mean(tmp_df.degree))
       
mean_clustering_list_du = list()
for age in age_group:
    tmp_df = combine_df[combine_df['agegroup'] == age]
    mean_clustering_list_du.append(np.mean(tmp_df.clustering))
    
mean_betweenness_list_du = list()
for age in age_group:
    tmp_df = combine_df[combine_df['agegroup'] == age]
    mean_betweenness_list_du.append(np.mean(tmp_df.betweenness))

mean_apd_list_du = list()
for age in age_group:
    tmp_df = apd_df[apd_df['agegroup'] == age]
    mean_apd_list_du.append(np.mean(tmp_df.apd))
    
    
fig = plt.figure()
ax1 = fig.add_subplot(2, 2, 1)
ax2 = fig.add_subplot(2, 2, 2)
ax3 = fig.add_subplot(2, 2, 3)
ax4 = fig.add_subplot(2, 2, 4)


X_d_du, model_d_du, pred_mean_d_du, pred_ci_d_du = regression(combine_df.agegroup, combine_df.degree)
ax1.plot(X_d_du, pred_mean_d_du, color='purple', ls='-', label='Dutch')
ax1.fill_between(X_d_du, pred_ci_d_du[:, 0], pred_ci_d_du[:, 1], 
                 color='purple', alpha=0.2)
ax1.plot(age_group, mean_degree_list_du, ls='--', color="purple")

ax1.set_xticks([16, 20, 30, 40, 50, 60, 70])
ax1.legend(loc='upper right')
ax1.set_xlabel('Age')
ax1.set_ylabel('Degree')
ax1.set_title('A.', position=(-0.15, 1), fontsize=22)


X_c_du, model_c_du, pred_mean_c_du, pred_ci_c_du = regression(combine_df.agegroup, combine_df.clustering)
ax2.plot(X_c_du, pred_mean_c_du, color='purple', ls='-')
ax2.fill_between(X_c_du, pred_ci_c_du[:, 0], pred_ci_c_du[:, 1], 
                 color='purple', alpha=0.2, label='Dutch')
ax2.plot(age_group, mean_clustering_list_du, ls='--', label ='Dutch', color="purple")

ax2.set_xticks([16, 20, 30, 40, 50, 60, 70])
ax2.set_xlabel('Age')
ax2.set_ylabel('Clustering Coefficient')
ax2.set_title('B.', position=(-0.15, 1), fontsize=22)


X_b_du, model_b_du, pred_mean_b_du, pred_ci_b_du = regression(combine_df.agegroup, combine_df.betweenness)
ax3.plot(X_b_du, pred_mean_b_du, color='purple', ls='-')
ax3.fill_between(X_b_du, pred_ci_b_du[:, 0], pred_ci_b_du[:, 1], 
                 color='purple', alpha=0.2, label='Dutch')
ax3.plot(age_group, mean_betweenness_list_du, ls='--', label ='Dutch', color="purple")

ax3.set_xticks([16, 20, 30, 40, 50, 60, 70])
ax3.set_xlabel('Age')
ax3.set_ylabel('Betweenness Centrality')
ax3.set_title('C.', position=(-0.15, 1), fontsize=22)


X_a_du, model_a_du, pred_mean_a_du, pred_ci_a_du = regression(apd_df.agegroup, apd_df.apd)
ax4.plot(X_a_du, pred_mean_a_du, color='purple', ls='-')
ax4.fill_between(X_a_du, pred_ci_a_du[:, 0], pred_ci_a_du[:, 1], 
                 color='purple', alpha=0.2, label='Dutch')
ax4.plot(age_group, mean_apd_list_du, ls='--', label ='Dutch', color="purple")

ax4.set_xticks([16, 20, 30, 40, 50, 60, 70])
ax4.set_xlabel('Age')
ax4.set_ylabel('Average Pairwise Distance')
ax4.set_title('D.', position=(-0.15, 1), fontsize=22)


plt.tight_layout()
plt.show()
plt.close()